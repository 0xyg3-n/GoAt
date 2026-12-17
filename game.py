# game.py
import time
import threading
import hashlib
import hmac
import secrets
import logging
import sqlalchemy as sa
from app import app, db, socketio, redis_client
from models import Round, Bet, User, Transaction, log_audit
from helpers import mask_nickname

logger = logging.getLogger(__name__)

# -------------------- Provably Fair Crash Point Generation --------------------
def crash_point_from_hash(hash_hex: str) -> float:
    """
    Convert a 64-character hex hash into a crash multiplier.
    Based on Bustabit's provably fair algorithm.
    """
    # Take first 8 bytes (16 hex chars) as a 64-bit integer
    r = int(hash_hex[:16], 16) / 2**64
    # This yields a number in [0,1). Apply inverse transform sampling:
    # crash = 1 / (1 - r). Enforce a maximum crash (e.g., 10000x)
    return min(round(1 / (1 - r), 2), 10000)

def generate_crash_point(server_seed: str, client_seed: str, round_nonce: int) -> float:
    message = f"{client_seed}:{round_nonce}"
    h = hmac.new(server_seed.encode(), message.encode(), hashlib.sha256).hexdigest()
    return crash_point_from_hash(h)

# -------------------- Game Engine (Redis‑backed with Phase Management) --------------------
class AviatorEngine:
    def __init__(self):
        self.phase = 'betting'          # betting, flying, crashed
        self.multiplier = 1.0
        self.crash_point = 1.0
        self.round_id = None
        self.round_record = None
        self.server_seed = None
        self.client_seed = "client_seed_constant"  # Could be per-user, but simplified
        self.nonce = 0
        self.lock = threading.Lock()
        self.last_multipliers = []       # store last 50 crash multipliers
        self.betting_end_time = 0

    def start_round(self):
        with app.app_context():
            with self.lock:
                # --- Betting Phase ---
                self.phase = 'betting'
                self.betting_end_time = time.time() + 10   # 10 seconds betting
                redis_client.set('round:phase', 'betting')
                round_id = f"round_{int(time.time())}"
                redis_client.set('round:id', round_id)
                socketio.emit('phase_change', {
                    'phase': 'betting',
                    'countdown': 10,
                    'round_id': round_id
                })
                # Start countdown broadcaster
                threading.Thread(target=self._broadcast_countdown, args=('betting', self.betting_end_time)).start()

                # Wait until betting ends (but we don't block the thread; we'll loop)
                while time.time() < self.betting_end_time:
                    time.sleep(0.1)
                    if self.phase != 'betting':   # could be interrupted
                        break

                # --- Flying Phase ---
                self.phase = 'flying'
                self.nonce += 1
                self.server_seed = secrets.token_hex(32)
                self.crash_point = generate_crash_point(self.server_seed, self.client_seed, self.nonce)
                self.multiplier = 1.0
                round_id = f"round_{int(time.time())}"
                redis_client.set('round:phase', 'flying')
                redis_client.set('round:id', round_id)
                redis_client.set(f'round:{round_id}:crash', self.crash_point)
                redis_client.delete(f'round:{round_id}:active_bets')   # fresh cache

                round_record = Round(
                    round_id=round_id,
                    seed_hash=hashlib.sha256(self.server_seed.encode()).hexdigest(),
                    server_seed=self.server_seed,
                    crash_multiplier=self.crash_point
                )
                db.session.add(round_record)
                db.session.commit()
                self.round_record = round_record

                socketio.emit('phase_change', {'phase': 'flying', 'round_id': round_id})
                socketio.emit('round_start', {
                    'round_id': round_id,
                    'seed_hash': round_record.seed_hash,
                    'crash': self.crash_point,
                    'time_until_start': 0
                })

                # Run increment loop (this will run until crash)
                self._increment_loop(round_id)

                # --- Crashed Phase ---
                self.phase = 'crashed'
                redis_client.set('round:phase', 'crashed')
                self.last_multipliers.append(self.crash_point)
                if len(self.last_multipliers) > 50:
                    self.last_multipliers.pop(0)
                socketio.emit('phase_change', {'phase': 'crashed'})
                socketio.emit('round_end', {
                    'crash': self.crash_point,
                    'history': self.last_multipliers,
                    'server_seed': self.server_seed
                })

                # Wait 2 seconds (result phase)
                time.sleep(2)

                # Loop back to betting
                self.start_round()

    def _broadcast_countdown(self, phase, end_time):
        """Send countdown updates every second during betting."""
        while self.phase == phase and time.time() < end_time:
            remaining = int(end_time - time.time())
            socketio.emit('countdown', {'phase': phase, 'seconds': remaining})
            time.sleep(1)

    def _increment_loop(self, round_id):
        step = 0.01
        while self.phase == 'flying' and self.multiplier < self.crash_point:
            time.sleep(0.1)
            with self.lock:
                self.multiplier += step
                redis_client.set(f'round:{round_id}:multiplier', self.multiplier)
                socketio.emit('multiplier', {'multiplier': round(self.multiplier, 2)})

                # Auto cashout checks
                active_bets = redis_client.hgetall(f'round:{round_id}:active_bets')
                for user_id, bet_id in active_bets.items():
                    bet_id = int(bet_id)
                    auto = Bet.query.get(bet_id).auto_cashout
                    if auto and self.multiplier >= auto:
                        self.process_cashout(bet_id, int(user_id), self.multiplier, auto=True)

    def process_cashout(self, bet_id, user_id, at_multiplier, auto=False):
        with app.app_context():
            try:
                with db.session.begin_nested():
                    bet = db.session.query(Bet).filter_by(id=bet_id).with_for_update().first()
                    if not bet or bet.cashed_out_at:
                        return
                    user = db.session.get(User, bet.user_id)
                    payout = bet.amount * at_multiplier

                    # Update balances based on demo flag
                    if bet.is_demo:
                        user.demo_locked_balance -= bet.amount
                        user.demo_balance += payout
                    else:
                        user.locked_balance -= bet.amount
                        user.balance += payout

                    bet.cashed_out_at = at_multiplier
                    bet.payout = payout
                    db.session.commit()

                # Remove from Redis cache
                redis_client.hdel(f'round:{bet.round_id}:active_bets', str(user_id))

                socketio.emit('cashout', {
                    'user': mask_nickname(user.nickname),
                    'avatar': user.avatar,
                    'amount': payout,
                    'multiplier': at_multiplier,
                    'bet_id': bet_id,
                    'user_id': user.id
                })
                log_audit(user.id, 'cashout', f'Bet {bet_id} at {at_multiplier}x payout {payout}')
            except Exception as e:
                db.session.rollback()
                logger.error(f"Cashout failed for bet {bet_id}: {e}")

    def manual_cashout(self, bet_id, user_id):
        with self.lock:
            phase = redis_client.get('round:phase')
            if phase != 'flying':
                return {'error': 'No active round or not flying phase'}
            multiplier = float(redis_client.get(f'round:{redis_client.get("round:id")}:multiplier') or 1.0)
        self.process_cashout(bet_id, user_id, multiplier)
        return {'success': True}

    def place_bet(self, user_id, amount, auto_cashout=None, is_demo=False):
        phase = redis_client.get('round:phase')
        if phase != 'betting':
            return {'error': 'Not betting phase'}

        round_id = redis_client.get('round:id')
        round_record = Round.query.filter_by(round_id=round_id).first()
        if not round_record:
            return {'error': 'Round not found'}

        max_retries = 3
        for attempt in range(max_retries):
            try:
                with db.session.begin_nested():
                    user = db.session.query(User).filter_by(id=user_id).with_for_update().first()
                    if not user:
                        return {'error': 'User not found'}

                    # Check balance based on demo flag
                    if is_demo:
                        if not user.is_admin:
                            return {'error': 'Demo mode only for admins'}
                        available = user.demo_balance - user.demo_locked_balance
                        if available < amount:
                            return {'error': 'Insufficient demo balance'}
                        # Lock funds
                        user.demo_locked_balance += amount
                    else:
                        if user.balance - user.locked_balance < amount:
                            return {'error': 'Insufficient balance'}
                        user.locked_balance += amount

                    # Check max 2 bets per round (by counting active bets in DB)
                    active_bets_count = Bet.query.filter_by(
                        user_id=user_id, round_id=round_record.id, cashed_out_at=None
                    ).count()
                    if active_bets_count >= 2:
                        return {'error': 'Maximum 2 bets per round'}

                    bet = Bet(
                        user_id=user_id,
                        round_id=round_record.id,
                        amount=amount,
                        auto_cashout=auto_cashout,
                        is_demo=is_demo
                    )
                    db.session.add(bet)
                    db.session.flush()

                    # Cache active bet in Redis
                    redis_client.hset(f'round:{round_id}:active_bets', user_id, bet.id)

                    # Record transaction (optional, for audit)
                    txn = Transaction(
                        user_id=user_id,
                        type='bet',
                        amount=-amount,
                        status='completed',
                        reference=f"BET-{bet.id}",
                        provider='system',
                        is_demo=is_demo
                    )
                    db.session.add(txn)

                    db.session.commit()
                    log_audit(user_id, 'place_bet', f'Amount {amount} round {round_id} demo={is_demo}')

                    socketio.emit('new_bet', {
                        'user': mask_nickname(user.nickname),
                        'avatar': user.avatar,
                        'amount': amount,
                        'auto': auto_cashout,
                        'bet_id': bet.id,
                        'user_id': user.id
                    })
                    return {'success': True, 'bet_id': bet.id}
            except sa.exc.OperationalError as e:
                db.session.rollback()
                if attempt == max_retries - 1:
                    logger.error(f"Failed to place bet after {max_retries} attempts: {e}")
                    return {'error': 'Database error, try again'}
                time.sleep(0.1 * (attempt + 1))
        return {'error': 'Unexpected error'}

engine = AviatorEngine()

def start_engine():
    time.sleep(2)
    engine.start_round()

threading.Thread(target=start_engine, daemon=True).start()
# routes.py
from flask import render_template_string, request, jsonify, session, redirect, url_for, abort
from app import app, db, limiter, redis_client, FAKE_USERS
from app import airtel_initiate_payment, mpesa_initiate_payment, send_money, initiate_payment
from app import verify_airtel_signature, verify_mpesa_signature
from app import logger, socketio   # added missing imports
from models import User, Round, Bet, Transaction, ChatMessage, AuditLog, PasswordReset, log_audit
from helpers import login_required, admin_required, csrf_protect, validate_kenyan_phone, mask_nickname, generate_referral_code
from templates import *
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from flask_limiter.util import get_remote_address   # added missing import
import secrets
import time

# -------------------- Webhook endpoints for payment callbacks (ENHANCED) --------------------
@app.route('/api/payment_callback/airtel', methods=['POST'])
def airtel_callback():
    payload = request.get_data(as_text=True)
    signature = request.headers.get('X-Signature', '')
    if not verify_airtel_signature(payload, signature):
        logger.error("Airtel webhook signature invalid")
        return jsonify({'status': 'signature_mismatch'}), 403

    data = request.json or request.form
    logger.info(f"Airtel callback received: {data}")

    ref = data.get('reference') or data.get('transactionId')
    if not ref:
        return jsonify({'status': 'missing_ref'}), 400

    with db.session.begin_nested():
        txn = Transaction.query.filter_by(reference=ref).first()
        if not txn:
            logger.warning(f"No transaction found for reference {ref}")
            return jsonify({'status': 'not_found'}), 404

        if txn.status != 'pending':
            return jsonify({'status': 'already_processed'}), 200

        if data.get('status') == 'SUCCESS':
            txn.status = 'completed'
            txn.completed_at = datetime.utcnow()
            # Credit the user
            user = User.query.get(txn.user_id)
            user.balance += txn.amount
            user.total_deposits += txn.amount
            # First deposit bonus
            if user.total_deposits == txn.amount:  # first deposit
                bonus = min(txn.amount, 20000)
                user.balance += bonus
                bonus_txn = Transaction(
                    user_id=user.id,
                    type='bonus',
                    amount=bonus,
                    status='completed',
                    reference=f"BONUS-{ref}",
                    provider='system',
                    is_demo=False
                )
                db.session.add(bonus_txn)
                # Referral bonus to referrer
                if user.referred_by:
                    referrer = User.query.get(user.referred_by)
                    if referrer:
                        referrer.balance += 50
                        ref_bonus = Transaction(
                            user_id=referrer.id,
                            type='bonus',
                            amount=50,
                            status='completed',
                            reference=f"REF-{user.id}",
                            provider='system',
                            is_demo=False
                        )
                        db.session.add(ref_bonus)
        else:
            txn.status = 'failed'

    db.session.commit()
    log_audit(txn.user_id, 'deposit_callback', f'Reference {ref} status {data.get("status")}')
    return jsonify({'status': 'ok'}), 200

@app.route('/api/payment_callback/mpesa', methods=['POST'])
def mpesa_callback():
    payload = request.get_data(as_text=True)
    signature = request.headers.get('X-Signature', '')
    if not verify_mpesa_signature(payload, signature):
        logger.error("M‑Pesa webhook signature invalid")
        return jsonify({'ResultCode': 1, 'ResultDesc': 'Signature mismatch'}), 403

    data = request.json
    logger.info(f"M‑Pesa callback received: {data}")

    if data and data.get('Body'):
        stk = data['Body'].get('stkCallback')
        if stk:
            checkout_id = stk.get('CheckoutRequestID')
            result_code = stk.get('ResultCode')
            with db.session.begin_nested():
                txn = Transaction.query.filter_by(reference=checkout_id).first()
                if txn and txn.status == 'pending':
                    if result_code == 0:
                        txn.status = 'completed'
                        txn.completed_at = datetime.utcnow()
                        # Extract amount and receipt
                        for item in stk.get('CallbackMetadata', {}).get('Item', []):
                            if item.get('Name') == 'Amount':
                                txn.amount = item.get('Value')
                            elif item.get('Name') == 'MpesaReceiptNumber':
                                txn.reference = item.get('Value')
                        # Credit user
                        user = User.query.get(txn.user_id)
                        user.balance += txn.amount
                        user.total_deposits += txn.amount
                        if user.total_deposits == txn.amount:  # first deposit
                            bonus = min(txn.amount, 20000)
                            user.balance += bonus
                            bonus_txn = Transaction(
                                user_id=user.id,
                                type='bonus',
                                amount=bonus,
                                status='completed',
                                reference=f"BONUS-{checkout_id}",
                                provider='system',
                                is_demo=False
                            )
                            db.session.add(bonus_txn)
                            if user.referred_by:
                                referrer = User.query.get(user.referred_by)
                                if referrer:
                                    referrer.balance += 50
                                    ref_bonus = Transaction(
                                        user_id=referrer.id,
                                        type='bonus',
                                        amount=50,
                                        status='completed',
                                        reference=f"REF-{user.id}",
                                        provider='system',
                                        is_demo=False
                                    )
                                    db.session.add(ref_bonus)
                    else:
                        txn.status = 'failed'
            db.session.commit()
    return jsonify({'ResultCode': 0, 'ResultDesc': 'Success'})

# -------------------- Routes: Pages --------------------
@app.route('/')
@login_required
def index():
    user = User.query.get(session['user_id'])
    return render_template_string(MAIN_TEMPLATE, user=user, FAKE_USERS=FAKE_USERS)

@app.route('/login')
def login_page():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template_string(LOGIN_TEMPLATE)

@app.route('/register')
def register_page():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template_string(REGISTER_TEMPLATE)

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        data = request.json
        phone = data.get('phone')
        user = User.query.filter_by(phone=phone).first()
        if user:
            token = secrets.token_urlsafe(32)
            expiry = datetime.utcnow() + timedelta(hours=1)
            reset = PasswordReset(user_id=user.id, token=token, expires_at=expiry)
            db.session.add(reset)
            db.session.commit()
            reset_link = url_for('reset_password', token=token, _external=True)
            return jsonify({'success': True, 'link': reset_link})
        else:
            return jsonify({'success': True, 'link': None})
    return render_template_string(FORGOT_PASSWORD_TEMPLATE)

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    reset = PasswordReset.query.filter_by(token=token, used=False).first()
    if not reset or reset.expires_at < datetime.utcnow():
        return "Invalid or expired token", 400
    if request.method == 'POST':
        data = request.json
        new_password = data.get('password')
        if len(new_password) < 8 or not any(c.isdigit() for c in new_password) or not any(c.isupper() for c in new_password):
            return jsonify({'error': 'Password must be at least 8 characters with a number and uppercase'}), 400
        user = User.query.get(reset.user_id)
        user.password_hash = generate_password_hash(new_password)
        reset.used = True
        db.session.commit()
        return jsonify({'success': True})
    return render_template_string(RESET_PASSWORD_TEMPLATE, token=token)

@app.route('/deposit')
@login_required
def deposit_page():
    return render_template_string(DEPOSIT_TEMPLATE)

@app.route('/withdraw')
@login_required
def withdraw_page():
    return render_template_string(WITHDRAW_TEMPLATE)

@app.route('/account')
@login_required
def account_page():
    user = User.query.get(session['user_id'])
    return render_template_string(ACCOUNT_TEMPLATE, user=user)

@app.route('/game-rules')
def game_rules():
    return render_template_string(GAME_RULES_TEMPLATE)

@app.route('/game-limits')
def game_limits():
    return render_template_string(GAME_LIMITS_TEMPLATE)

@app.route('/how-to-play')
def how_to_play():
    return render_template_string(HOW_TO_PLAY_TEMPLATE)

@app.route('/refer-earn')
@login_required
def refer_earn():
    user = User.query.get(session['user_id'])
    return render_template_string(REFER_TEMPLATE, user=user)

@app.route('/faq')
def faq():
    return render_template_string(FAQ_TEMPLATE)

@app.route('/admin')
@admin_required
def admin_panel():
    return render_template_string(ADMIN_TEMPLATE)

# -------------------- New API Endpoint for Round History --------------------
@app.route('/api/rounds/history', methods=['GET'])
def rounds_history():
    limit = request.args.get('limit', 50, type=int)
    rounds = Round.query.order_by(Round.started_at.desc()).limit(limit).all()
    history = []
    for r in reversed(rounds):
        history.append({
            'round_id': r.round_id,
            'crash': r.crash_multiplier,
            'started_at': r.started_at.isoformat()
        })
    return jsonify(history)

# Admin API endpoints
@app.route('/api/admin/users', methods=['GET'])
@admin_required
def admin_get_users():
    users = User.query.all()
    return jsonify([{
        'id': u.id,
        'phone': u.phone,
        'nickname': u.nickname,
        'balance': u.balance,
        'is_active': u.is_active,
        'is_admin': u.is_admin,
        'kyc_verified': u.kyc_verified,
        'total_deposits': u.total_deposits,
        'created_at': u.created_at.isoformat()
    } for u in users])

@app.route('/api/admin/user/<int:user_id>/toggle_ban', methods=['POST'])
@admin_required
@csrf_protect
def admin_toggle_ban(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    log_audit(session['user_id'], 'admin_toggle_ban', f'User {user_id} active={user.is_active}')
    return jsonify({'success': True})

@app.route('/api/admin/transactions', methods=['GET'])
@admin_required
def admin_get_transactions():
    txs = Transaction.query.order_by(Transaction.created_at.desc()).limit(100).all()
    return jsonify([{
        'id': t.id,
        'user_id': t.user_id,
        'type': t.type,
        'amount': t.amount,
        'status': t.status,
        'reference': t.reference,
        'provider': t.provider,
        'created_at': t.created_at.isoformat()
    } for t in txs])

@app.route('/api/admin/approve_withdrawal/<int:txn_id>', methods=['POST'])
@admin_required
@csrf_protect
def admin_approve_withdrawal(txn_id):
    txn = Transaction.query.get_or_404(txn_id)
    if txn.type != 'withdrawal' or txn.status != 'pending':
        return jsonify({'error': 'Invalid transaction'}), 400

    user = User.query.get(txn.user_id)
    result = send_money(user.phone, txn.amount, f"WD-{txn.id}")
    if result['success']:
        txn.status = 'completed'
        txn.reference = result['transaction_id']
        txn.completed_at = datetime.utcnow()
        # Reduce locked balance (already locked when requested)
        user.locked_balance -= txn.amount
        db.session.commit()
        log_audit(user.id, 'withdrawal_approved', f'Amount {txn.amount} ref {result["transaction_id"]}')
        return jsonify({'success': True})
    else:
        return jsonify({'error': f'Payment failed: {result["message"]}'}), 500

@app.route('/api/admin/reject_withdrawal/<int:txn_id>', methods=['POST'])
@admin_required
@csrf_protect
def admin_reject_withdrawal(txn_id):
    txn = Transaction.query.get_or_404(txn_id)
    if txn.type != 'withdrawal' or txn.status != 'pending':
        return jsonify({'error': 'Invalid transaction'}), 400

    user = User.query.get(txn.user_id)
    # Unlock funds
    user.locked_balance -= txn.amount
    txn.status = 'failed'
    db.session.commit()
    log_audit(user.id, 'withdrawal_rejected', f'Amount {txn.amount}')
    return jsonify({'success': True})

@app.route('/api/admin/game_stats', methods=['GET'])
@admin_required
def admin_game_stats():
    total_bets = Bet.query.count()
    total_wagered = db.session.query(db.func.sum(Bet.amount)).scalar() or 0
    total_payouts = db.session.query(db.func.sum(Bet.payout)).scalar() or 0
    house_edge = ((total_wagered - total_payouts) / total_wagered * 100) if total_wagered else 0
    recent_rounds = Round.query.order_by(Round.started_at.desc()).limit(10).all()
    return jsonify({
        'total_bets': total_bets,
        'total_wagered': total_wagered,
        'total_payouts': total_payouts,
        'house_edge': round(house_edge, 2),
        'recent_rounds': [{
            'round_id': r.round_id,
            'crash': r.crash_multiplier,
            'started_at': r.started_at.isoformat()
        } for r in recent_rounds]
    })

# -------------------- API Routes (with CSRF protection) --------------------
@app.route('/api/register', methods=['POST'])
@limiter.limit("5 per minute")
def api_register():
    data = request.json
    phone = data.get('phone')
    nickname = data.get('nickname')
    password = data.get('password')
    referral = data.get('referral')

    if len(password) < 8 or not any(c.isdigit() for c in password) or not any(c.isupper() for c in password):
        return jsonify({'error': 'Password must be at least 8 characters with a number and uppercase'}), 400

    valid, cleaned_phone = validate_kenyan_phone(phone)
    if not valid:
        return jsonify({'error': 'Phone must be in format +254 712345678 or +254 112345678'}), 400

    if User.query.filter_by(phone=cleaned_phone).first():
        return jsonify({'error': 'Phone already registered'}), 400
    if User.query.filter_by(nickname=nickname).first():
        return jsonify({'error': 'Nickname taken'}), 400

    ref_code = generate_referral_code()
    referred_by = None
    if referral:
        referrer = User.query.filter_by(referral_code=referral).first()
        if referrer:
            referred_by = referrer.id

    user = User(
        phone=cleaned_phone,
        nickname=nickname,
        password_hash=generate_password_hash(password),
        referral_code=ref_code,
        referred_by=referred_by,
        balance=0.0,
        avatar='👤'
    )
    db.session.add(user)
    db.session.commit()
    session.permanent = True
    session['user_id'] = user.id
    log_audit(user.id, 'register', f'Phone {cleaned_phone}')

    socketio.emit('chat_message', {
        'user': '🤖 bitpesa',
        'avatar': '🤖',
        'message': f'Hey {nickname}, welcome to bitpesa!',
        'timestamp': datetime.utcnow().isoformat()
    })
    return jsonify({'success': True, 'user': {'nickname': user.nickname, 'balance': user.balance}})

def login_rate_key():
    data = request.get_json(silent=True) or {}
    username = data.get('phone', '')
    return f"{get_remote_address()}:{username}"

@app.route('/api/login', methods=['POST'])
@limiter.limit("5 per 15 minutes", key_func=login_rate_key)
def api_login():
    data = request.json
    phone = data.get('phone')
    password = data.get('password')

    valid, cleaned_phone = validate_kenyan_phone(phone)
    if not valid:
        return jsonify({'error': 'Phone must be in format +254 712345678 or +254 112345678'}), 400

    user = User.query.filter_by(phone=cleaned_phone).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'error': 'Invalid credentials'}), 401

    session.permanent = True
    session['user_id'] = user.id
    log_audit(user.id, 'login', '')

    socketio.emit('chat_message', {
        'user': '🤖 bitpesa',
        'avatar': '🤖',
        'message': f'Hey {user.nickname}, welcome back to bitpesa!',
        'timestamp': datetime.utcnow().isoformat()
    })
    return jsonify({'success': True, 'user': {'nickname': user.nickname, 'balance': user.balance}})

@app.route('/api/logout', methods=['POST'])
@csrf_protect
def api_logout():
    user_id = session.pop('user_id', None)
    if user_id:
        log_audit(user_id, 'logout', '')
    return jsonify({'success': True})

@app.route('/api/balance', methods=['GET'])
@login_required
def api_balance():
    user = User.query.get(session['user_id'])
    return jsonify({'balance': user.balance, 'demo_balance': user.demo_balance})

# MODIFIED deposit API to use pending transaction
@app.route('/api/deposit', methods=['POST'])
@login_required
@csrf_protect
@limiter.limit("5 per minute")
def api_deposit():
    user = User.query.get(session['user_id'])
    data = request.json
    amount = float(data.get('amount', 0))
    if amount < 500:
        return jsonify({'error': 'Minimum deposit is 500 KES'}), 400

    # Create a unique reference for this deposit attempt
    ref = f"DEP-{user.id}-{int(time.time())}-{secrets.token_hex(4)}"

    # Create pending transaction
    txn = Transaction(
        user_id=user.id,
        type='deposit',
        amount=amount,
        status='pending',
        reference=ref,
        provider=PAYMENT_PROVIDER,
        is_demo=False
    )
    db.session.add(txn)
    db.session.commit()   # commit to get ID, but we'll update after payment call

    # Initiate payment
    result = initiate_payment(user.phone, amount, ref)

    if result['success']:
        # Update transaction with provider's transaction ID
        txn.reference = result['transaction_id']   # store provider's ID
        db.session.commit()
        return jsonify({'success': True, 'message': 'Payment initiated, please complete on your phone'})
    else:
        txn.status = 'failed'
        db.session.commit()
        return jsonify({'error': f'Payment failed: {result["message"]}'}), 400

@app.route('/api/withdraw', methods=['POST'])
@login_required
@csrf_protect
@limiter.limit("3 per hour")
def api_withdraw():
    user = User.query.get(session['user_id'])
    data = request.json
    amount = float(data.get('amount', 0))
    if amount < 500:
        return jsonify({'error': 'Minimum withdrawal is 500 KES'}), 400
    if user.balance - user.locked_balance < amount:
        return jsonify({'error': 'Insufficient available balance'}), 400

    # Lock funds
    user.locked_balance += amount
    tx = Transaction(user_id=user.id, type='withdrawal', amount=amount, status='pending', provider=PAYMENT_PROVIDER, is_demo=False)
    db.session.add(tx)
    db.session.commit()
    log_audit(user.id, 'withdraw_request', f'Amount {amount}')
    return jsonify({'success': True, 'new_balance': user.balance})

@app.route('/api/bets/history', methods=['GET'])
@login_required
def api_bets_history():
    user_id = session['user_id']
    bets = Bet.query.filter_by(user_id=user_id).order_by(Bet.created_at.desc()).limit(20).all()
    return jsonify([{
        'id': b.id,
        'amount': b.amount,
        'cashed_out_at': b.cashed_out_at,
        'payout': b.payout,
        'round_id': b.round_id
    } for b in bets])

@app.route('/api/top/winners', methods=['GET'])
def api_top_winners():
    since = datetime.utcnow() - timedelta(days=1)
    top = db.session.query(
        Bet.user_id,
        db.func.sum(Bet.payout).label('total')
    ).filter(Bet.cashed_out_at != None, Bet.created_at >= since).group_by(Bet.user_id).order_by(db.desc('total')).limit(10).all()
    result = []
    for user_id, total in top:
        user = User.query.get(user_id)
        if user:
            result.append({'user': mask_nickname(user.nickname), 'total': round(total, 2)})
    return jsonify(result)

@app.route('/api/update_profile', methods=['POST'])
@login_required
@csrf_protect
def api_update_profile():
    user = User.query.get(session['user_id'])
    data = request.json
    nickname = data.get('nickname')
    phone = data.get('phone')
    avatar = data.get('avatar')

    if nickname and nickname != user.nickname:
        if User.query.filter_by(nickname=nickname).first():
            return jsonify({'error': 'Nickname already taken'}), 400
        user.nickname = nickname

    if phone:
        valid, cleaned_phone = validate_kenyan_phone(phone)
        if not valid:
            return jsonify({'error': 'Invalid phone format'}), 400
        if cleaned_phone != user.phone and User.query.filter_by(phone=cleaned_phone).first():
            return jsonify({'error': 'Phone already registered'}), 400
        user.phone = cleaned_phone

    if avatar:
        allowed_avatars = ['👨', '👩', '🧑', '👦', '👧', '🧔', '👵', '👴', '🦸', '🦸‍♀️', '🦸‍♂️', '🦹', '🦹‍♀️', '🦹‍♂️', '🐶', '🐱', '🐼', '🐧', '🐨', '🦊']
        if avatar in allowed_avatars:
            user.avatar = avatar

    db.session.commit()
    return jsonify({'success': True})
# sockets.py
from flask import session
from flask_socketio import emit  # <-- added missing import
from app import app, db, socketio, redis_client
from models import User, ChatMessage, log_audit
from helpers import mask_nickname
from game import engine
from datetime import datetime

def get_bot_reply(msg, username):
    msg_lower = msg.lower().strip()
    if msg_lower in ['hi', 'hello', 'hey', 'hello there', 'hi there']:
        return f"Hey {username}! How can I assist you today?"
    elif 'how to bet' in msg_lower or 'how do i bet' in msg_lower:
        return "To place a bet, select your amount and click the BET button. You can also set an auto cashout multiplier. Good luck!"
    elif 'deposit' in msg_lower:
        return "To deposit, go to the Deposit page via the menu. Minimum deposit is 500 KES."
    elif 'withdraw' in msg_lower:
        return "Withdrawals can be requested from the Withdraw page. Minimum withdrawal is 500 KES."
    elif 'balance' in msg_lower:
        return "Your current balance is shown at the top. You can check it anytime."
    elif 'help' in msg_lower:
        return "I can help with betting, deposits, withdrawals, and rules. Just ask!"
    elif 'provably fair' in msg_lower or 'fairness' in msg_lower:
        return "This game is Provably Fair! Each round's crash point is generated from a secret seed, which is revealed after the round. You can verify it."
    elif 'highest multiplier' in msg_lower or 'max win' in msg_lower:
        return "The maximum possible multiplier is 100.0x, but it's very rare! You can win big if you cash out at the right time."
    elif 'rules' in msg_lower:
        return "Place bets before the plane takes off. Cash out before it crashes to win. If you don't cash out, you lose your bet. You can place up to two bets per round."
    elif 'two bets' in msg_lower:
        return "Yes, you can place two bets per round – one on the left (manual) and one on the right (auto or manual)."
    elif 'auto cashout' in msg_lower:
        return "Auto cashout lets you set a multiplier where your bet will automatically cash out. Use the right card to set it."
    elif 'thank' in msg_lower:
        return f"You're welcome, {username}! Enjoy the game!"
    elif 'how are you' in msg_lower:
        return "I'm just a bot, but I'm feeling great! Thanks for asking."
    elif 'what is bitpesa' in msg_lower:
        return "bitpesa is a gaming platform where you can play the Aviator crash game. We offer real deposits and withdrawals via Airtel and M‑Pesa."
    else:
        return f"Thanks for your message, {username}. Enjoy the game!"

@socketio.on('connect')
def handle_connect():
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
        if user:
            emit('connected', {'user': user.nickname, 'balance': user.balance, 'avatar': user.avatar})
            socketio.emit('chat_message', {
                'user': '🤖 bitpesa',
                'avatar': '🤖',
                'message': f'Hey {user.nickname}, welcome to bitpesa! How can I help?',
                'timestamp': datetime.utcnow().isoformat()
            })

@socketio.on('send_message')
def handle_message(data):
    if 'user_id' not in session:
        return
    user = User.query.get(session['user_id'])
    msg = data.get('message', '').strip()
    if not msg:
        return
    chat_msg = ChatMessage(user_id=user.id, message=msg)
    db.session.add(chat_msg)
    db.session.commit()
    emit('chat_message', {
        'user': mask_nickname(user.nickname),
        'avatar': user.avatar,
        'message': msg,
        'timestamp': datetime.utcnow().isoformat()
    }, broadcast=True)

    bot_reply = get_bot_reply(msg, user.nickname)
    emit('chat_message', {
        'user': '🤖 bitpesa',
        'avatar': '🤖',
        'message': bot_reply,
        'timestamp': datetime.utcnow().isoformat()
    }, broadcast=True)

@socketio.on('place_bet')
def handle_place_bet(data):
    if 'user_id' not in session:
        emit('error', {'message': 'Not logged in'})
        return
    user_id = session['user_id']
    amount = data.get('amount')
    auto_cashout = data.get('auto_cashout')
    is_demo = data.get('is_demo', False)
    if not amount or amount <= 0:
        emit('error', {'message': 'Invalid bet amount'})
        return
    result = engine.place_bet(user_id, amount, auto_cashout, is_demo)
    if 'error' in result:
        emit('error', {'message': result['error']})
    else:
        emit('bet_placed', {'bet_id': result['bet_id']})

@socketio.on('cashout')
def handle_cashout(data):
    if 'user_id' not in session:
        emit('error', {'message': 'Not logged in'})
        return
    bet_id = data.get('bet_id')
    if not bet_id:
        return
    result = engine.manual_cashout(bet_id, session['user_id'])
    if 'error' in result:
        emit('error', {'message': result['error']})
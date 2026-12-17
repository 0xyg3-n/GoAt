# helpers.py
import random
import string
from functools import wraps
from flask import session, abort, request, redirect, url_for
from models import User

def validate_kenyan_phone(phone):
    cleaned = phone.replace(' ', '')
    if not cleaned.startswith('+254') or len(cleaned) != 13:
        return False, None
    rest = cleaned[4:]
    if not rest.isdigit():
        return False, None
    if rest[0] not in ('7', '1'):
        return False, None
    return True, cleaned

def mask_nickname(nick):
    if len(nick) <= 2:
        return nick
    return nick[0] + '***' + nick[-1]

def generate_referral_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

def csrf_protect(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if request.method == 'POST':
            token = session.get('csrf_token')
            if not token or token != request.headers.get('X-CSRFToken'):
                abort(403, 'CSRF token missing or invalid')
        return f(*args, **kwargs)
    return decorated

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    @login_required
    def decorated(*args, **kwargs):
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated
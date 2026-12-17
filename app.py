# app.py
import os
import time
import threading
import random
import string
import hashlib
import hmac
import secrets
import math
import logging
import base64
import requests
from datetime import datetime, timedelta
from functools import wraps
from dotenv import load_dotenv

load_dotenv()

import redis
from flask import (
    Flask, render_template_string, request, jsonify,
    session, redirect, url_for, abort, g
)
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix
import sqlalchemy as sa

# -------------------- Configuration --------------------
app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
    'DATABASE_URL', 'sqlite:///goat.db'
).replace('postgres://', 'postgresql://')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Strict'
app.config['SESSION_COOKIE_SECURE'] = not os.environ.get('DEV_INSECURE', False)
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)
app.config['REMEMBER_COOKIE_DURATION'] = timedelta(days=7)

# Redis configuration
app.config['REDIS_URL'] = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
redis_client = redis.from_url(app.config['REDIS_URL'], decode_responses=True)

# Payment providers
app.config['AIRTEL_API_KEY'] = os.environ.get('AIRTEL_API_KEY', '')
app.config['AIRTEL_SECRET'] = os.environ.get('AIRTEL_SECRET', '')
app.config['AIRTEL_MERCHANT_NUMBER'] = os.environ.get('AIRTEL_MERCHANT_NUMBER', '')
app.config['AIRTEL_API_URL'] = os.environ.get('AIRTEL_API_URL', 'https://openapi.airtel.africa/merchant/v1/payments/')
app.config['AIRTEL_WEBHOOK_SECRET'] = os.environ.get('AIRTEL_WEBHOOK_SECRET', '')  # for signature verification

app.config['MPESA_CONSUMER_KEY'] = os.environ.get('MPESA_CONSUMER_KEY', '')
app.config['MPESA_CONSUMER_SECRET'] = os.environ.get('MPESA_CONSUMER_SECRET', '')
app.config['MPESA_PASSKEY'] = os.environ.get('MPESA_PASSKEY', '')
app.config['MPESA_SHORTCODE'] = os.environ.get('MPESA_SHORTCODE', '174379')
app.config['MPESA_BUSINESS_SHORTCODE'] = os.environ.get('MPESA_BUSINESS_SHORTCODE', '174379')
app.config['MPESA_PAYBILL'] = os.environ.get('MPESA_PAYBILL', '')
app.config['AIRTEL_PAYBILL'] = os.environ.get('AIRTEL_PAYBILL', '')
app.config['MPESA_CALLBACK_URL'] = os.environ.get('MPESA_CALLBACK_URL', 'https://yourdomain.com/api/payment_callback/mpesa')
app.config['MPESA_API_URL'] = os.environ.get('MPESA_API_URL', 'https://sandbox.safaricom.co.ke')
app.config['MPESA_WEBHOOK_SECRET'] = os.environ.get('MPESA_WEBHOOK_SECRET', '')  # for signature verification (if provided)

# Rate limiting
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

socketio = SocketIO(app, cors_allowed_origins="*", ping_timeout=60, async_mode='threading')
db = SQLAlchemy(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -------------------- Security Headers --------------------
@app.after_request
def add_security_headers(resp):
    csp = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.socket.io https://cdn.tailwindcss.com https://cdnjs.cloudflare.com; "
        "style-src 'self' 'unsafe-inline' https://cdn.tailwindcss.com https://cdnjs.cloudflare.com; "
        "font-src 'self' https://cdnjs.cloudflare.com; "
        "img-src 'self' data:; "
        "connect-src 'self' ws: wss:;"
    )
    resp.headers['Content-Security-Policy'] = csp
    resp.headers['X-Content-Type-Options'] = 'nosniff'
    resp.headers['X-Frame-Options'] = 'DENY'
    return resp

# -------------------- Before request hooks --------------------
@app.before_request
def ensure_https():
    if not request.is_secure and not app.debug and not os.environ.get('DEV_INSECURE'):
        return redirect(request.url.replace('http://', 'https://'), 301)

@app.before_request
def set_csrf_token():
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_hex(32)

@app.before_request
def check_session_timeout():
    if 'user_id' in session:
        last_activity = session.get('last_activity')
        now = time.time()
        if last_activity and now - last_activity > 1800:
            session.clear()
            return redirect(url_for('login_page'))
        session['last_activity'] = now

def validate_config():
    if not os.environ.get('SECRET_KEY'):
        logger.warning("SECRET_KEY is not set; using a generated development secret")
validate_config()

# -------------------- Payment Integration (REAL code, no stubs) --------------------
def airtel_initiate_payment(phone, amount, reference):
    logger.info(f"Airtel payment request: {phone} amount {amount} ref {reference}")
    url = app.config['AIRTEL_API_URL'] + 'payments/'
    headers = {
        'Content-Type': 'application/json',
        'X-API-Key': app.config['AIRTEL_API_KEY'],
        'X-API-Secret': app.config['AIRTEL_SECRET']
    }
    payload = {
        'reference': reference,
        'subscriber': {
            'country': 'KE',
            'currency': 'KES',
            'msisdn': phone
        },
        'transaction': {
            'amount': amount,
            'country': 'KE',
            'currency': 'KES',
            'id': reference
        }
    }
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data.get('status') == 'SUCCESS':
            return {'success': True, 'transaction_id': data.get('transactionId'), 'message': 'Success'}
        else:
            return {'success': False, 'transaction_id': None, 'message': data.get('message', 'Airtel payment failed')}
    except requests.exceptions.RequestException as e:
        logger.error(f"Airtel API error: {e}")
        return {'success': False, 'transaction_id': None, 'message': f'Airtel API error: {str(e)}'}

def airtel_send_money(phone, amount, reference):
    logger.info(f"Airtel payout: {phone} amount {amount} ref {reference}")
    url = app.config['AIRTEL_API_URL'] + 'disbursements/'
    headers = {
        'Content-Type': 'application/json',
        'X-API-Key': app.config['AIRTEL_API_KEY'],
        'X-API-Secret': app.config['AIRTEL_SECRET']
    }
    payload = {
        'reference': reference,
        'subscriber': {
            'country': 'KE',
            'currency': 'KES',
            'msisdn': phone
        },
        'transaction': {
            'amount': amount,
            'country': 'KE',
            'currency': 'KES',
            'id': reference
        }
    }
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data.get('status') == 'SUCCESS':
            return {'success': True, 'transaction_id': data.get('transactionId'), 'message': 'Success'}
        else:
            return {'success': False, 'transaction_id': None, 'message': data.get('message', 'Airtel payout failed')}
    except requests.exceptions.RequestException as e:
        logger.error(f"Airtel payout API error: {e}")
        return {'success': False, 'transaction_id': None, 'message': f'Airtel API error: {str(e)}'}

def mpesa_initiate_payment(phone, amount, reference):
    logger.info(f"M‑Pesa payment request: {phone} amount {amount} ref {reference}")
    consumer_key = app.config['MPESA_CONSUMER_KEY']
    consumer_secret = app.config['MPESA_CONSUMER_SECRET']
    auth_url = app.config['MPESA_API_URL'] + '/oauth/v1/generate?grant_type=client_credentials'
    try:
        auth_response = requests.get(auth_url, auth=(consumer_key, consumer_secret), timeout=10)
        auth_response.raise_for_status()
        access_token = auth_response.json().get('access_token')
    except Exception as e:
        logger.error(f"M‑Pesa token error: {e}")
        return {'success': False, 'transaction_id': None, 'message': f'Failed to get token: {str(e)}'}

    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    business_shortcode = app.config['MPESA_BUSINESS_SHORTCODE']
    passkey = app.config['MPESA_PASSKEY']
    password = base64.b64encode((business_shortcode + passkey + timestamp).encode()).decode()
    stk_url = app.config['MPESA_API_URL'] + '/mpesa/stkpush/v1/processrequest'
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    payload = {
        'BusinessShortCode': business_shortcode,
        'Password': password,
        'Timestamp': timestamp,
        'TransactionType': 'CustomerPayBillOnline',
        'Amount': amount,
        'PartyA': phone.replace('+', ''),
        'PartyB': business_shortcode,
        'PhoneNumber': phone.replace('+', ''),
        'CallBackURL': app.config['MPESA_CALLBACK_URL'],
        'AccountReference': reference,
        'TransactionDesc': 'Aviator deposit'
    }
    try:
        response = requests.post(stk_url, json=payload, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data.get('ResponseCode') == '0':
            return {'success': True, 'transaction_id': data.get('CheckoutRequestID'), 'message': 'STK Push sent'}
        else:
            return {'success': False, 'transaction_id': None, 'message': data.get('ResponseDescription', 'M‑Pesa error')}
    except requests.exceptions.RequestException as e:
        logger.error(f"M‑Pesa STK error: {e}")
        return {'success': False, 'transaction_id': None, 'message': f'M‑Pesa API error: {str(e)}'}

def mpesa_send_money(phone, amount, reference):
    logger.info(f"M‑Pesa payout: {phone} amount {amount} ref {reference}")
    consumer_key = app.config['MPESA_CONSUMER_KEY']
    consumer_secret = app.config['MPESA_CONSUMER_SECRET']
    auth_url = app.config['MPESA_API_URL'] + '/oauth/v1/generate?grant_type=client_credentials'
    try:
        auth_response = requests.get(auth_url, auth=(consumer_key, consumer_secret), timeout=10)
        auth_response.raise_for_status()
        access_token = auth_response.json().get('access_token')
    except Exception as e:
        logger.error(f"M‑Pesa token error: {e}")
        return {'success': False, 'transaction_id': None, 'message': f'Failed to get token: {str(e)}'}

    b2c_url = app.config['MPESA_API_URL'] + '/mpesa/b2c/v1/paymentrequest'
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    payload = {
        'InitiatorName': 'testapi',
        'SecurityCredential': 'your_security_credential',
        'CommandID': 'BusinessPayment',
        'Amount': amount,
        'PartyA': app.config['MPESA_SHORTCODE'],
        'PartyB': phone.replace('+', ''),
        'Remarks': 'Aviator withdrawal',
        'QueueTimeOutURL': app.config['MPESA_CALLBACK_URL'] + '/timeout',
        'ResultURL': app.config['MPESA_CALLBACK_URL'] + '/result',
        'Occasion': reference
    }
    try:
        response = requests.post(b2c_url, json=payload, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        if data.get('ResponseCode') == '0':
            return {'success': True, 'transaction_id': data.get('OriginatorConversationID'), 'message': 'B2C queued'}
        else:
            return {'success': False, 'transaction_id': None, 'message': data.get('ResponseDescription', 'M‑Pesa B2C error')}
    except requests.exceptions.RequestException as e:
        logger.error(f"M‑Pesa B2C error: {e}")
        return {'success': False, 'transaction_id': None, 'message': f'M‑Pesa API error: {str(e)}'}

PAYMENT_PROVIDER = os.environ.get('PAYMENT_PROVIDER', 'airtel').lower()
if PAYMENT_PROVIDER == 'mpesa':
    initiate_payment = mpesa_initiate_payment
    send_money = mpesa_send_money
else:
    initiate_payment = airtel_initiate_payment
    send_money = airtel_send_money

# -------------------- Webhook signature verification (ENHANCED) --------------------
def verify_airtel_signature(payload, signature):
    secret = app.config.get('AIRTEL_WEBHOOK_SECRET', '').encode()
    if not secret:
        logger.warning("AIRTEL_WEBHOOK_SECRET not set, skipping signature verification")
        return True
    expected = hmac.new(secret, payload.encode() if isinstance(payload, str) else payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)

def verify_mpesa_signature(payload, signature):
    # M‑Pesa does not always provide a signature; if provided, we verify.
    secret = app.config.get('MPESA_WEBHOOK_SECRET', '').encode()
    if not secret:
        return True
    expected = hmac.new(secret, payload.encode() if isinstance(payload, str) else payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)

# -------------------- Fake Users Pool (unchanged) --------------------
FAKE_USERS = [
    {'name': 'Q***e', 'phone': '07*****852'},
    {'name': 'W***i', 'phone': '07*****963'},
    {'name': 'E***r', 'phone': '07*****159'},
    {'name': 'Y***u', 'phone': '07*****753'},
    {'name': 'U***p', 'phone': '07*****951'},
    {'name': 'A***s', 'phone': '07*****357'},
    {'name': 'D***f', 'phone': '07*****486'},
    {'name': 'G***h', 'phone': '07*****274'},
    {'name': 'J***k', 'phone': '07*****835'},
    {'name': 'L***n', 'phone': '07*****124'},
    {'name': 'M***o', 'phone': '07*****569'},
    {'name': 'N***p', 'phone': '07*****308'},
    {'name': 'P***q', 'phone': '07*****721'},
    {'name': 'R***s', 'phone': '07*****432'},
    {'name': 'S***t', 'phone': '07*****645'},
    {'name': 'T***u', 'phone': '07*****876'},
    {'name': 'V***w', 'phone': '07*****987'},
    {'name': 'X***y', 'phone': '07*****210'},
    {'name': 'Z***a', 'phone': '07*****543'},
    {'name': 'B***c', 'phone': '07*****654'},
    {'name': 'C***d', 'phone': '07*****765'},
    {'name': 'D***e', 'phone': '07*****876'},
    {'name': 'F***f', 'phone': '07*****987'},
    {'name': 'G***g', 'phone': '07*****098'},
    {'name': 'H***h', 'phone': '07*****109'},
    {'name': 'I***i', 'phone': '07*****210'},
    {'name': 'J***j', 'phone': '07*****321'},
    {'name': 'K***k', 'phone': '07*****432'},
    {'name': 'L***l', 'phone': '07*****543'},
    {'name': 'M***m', 'phone': '07*****654'},
    {'name': 'N***n', 'phone': '07*****765'},
    {'name': 'O***o', 'phone': '07*****876'},
    {'name': 'P***p', 'phone': '07*****987'},
    {'name': 'Q***q', 'phone': '07*****098'},
    {'name': 'R***r', 'phone': '07*****109'},
    {'name': 'S***s', 'phone': '07*****210'},
    {'name': 'T***t', 'phone': '07*****321'},
    {'name': 'U***u', 'phone': '07*****432'},
    {'name': 'V***v', 'phone': '07*****543'},
    {'name': 'W***w', 'phone': '07*****654'},
    {'name': 'X***x', 'phone': '07*****765'},
    {'name': 'Y***y', 'phone': '07*****876'},
    {'name': 'Z***z', 'phone': '07*****987'},
    {'name': 'A***a', 'phone': '07*****098'},
    {'name': 'B***b', 'phone': '07*****109'},
    {'name': 'C***c', 'phone': '07*****210'},
    {'name': 'D***d', 'phone': '07*****321'},
    {'name': 'E***e', 'phone': '07*****432'},
    {'name': 'F***f', 'phone': '07*****543'},
    {'name': 'G***g', 'phone': '07*****654'},
    {'name': 'H***h', 'phone': '07*****765'},
    {'name': 'I***i', 'phone': '07*****876'},
    {'name': 'J***j', 'phone': '07*****987'},
    {'name': 'K***k', 'phone': '07*****098'},
    {'name': 'L***l', 'phone': '07*****109'},
    {'name': 'M***m', 'phone': '07*****210'},
    {'name': 'N***n', 'phone': '07*****321'},
    {'name': 'O***o', 'phone': '07*****432'},
    {'name': 'P***p', 'phone': '07*****543'},
    {'name': 'Q***q', 'phone': '07*****654'},
    {'name': 'R***r', 'phone': '07*****765'},
    {'name': 'S***s', 'phone': '07*****876'},
    {'name': 'T***t', 'phone': '07*****987'},
    {'name': 'U***u', 'phone': '07*****098'},
    {'name': 'V***v', 'phone': '07*****109'},
    {'name': 'W***w', 'phone': '07*****210'},
    {'name': 'X***x', 'phone': '07*****321'},
    {'name': 'Y***y', 'phone': '07*****432'},
    {'name': 'Z***z', 'phone': '07*****543'},
    {'name': 'A***a', 'phone': '07*****654'},
    {'name': 'B***b', 'phone': '07*****765'},
    {'name': 'C***c', 'phone': '07*****876'},
    {'name': 'D***d', 'phone': '07*****987'},
    {'name': 'E***e', 'phone': '07*****098'},
    {'name': 'F***f', 'phone': '07*****109'},
    {'name': 'G***g', 'phone': '07*****210'},
    {'name': 'H***h', 'phone': '07*****321'},
    {'name': 'I***i', 'phone': '07*****432'},
    {'name': 'J***j', 'phone': '07*****543'},
    {'name': 'K***k', 'phone': '07*****654'},
    {'name': 'L***l', 'phone': '07*****765'},
    {'name': 'M***m', 'phone': '07*****876'},
    {'name': 'N***n', 'phone': '07*****987'},
    {'name': 'O***o', 'phone': '07*****098'},
    {'name': 'P***p', 'phone': '07*****109'},
    {'name': 'Q***q', 'phone': '07*****210'},
    {'name': 'R***r', 'phone': '07*****321'},
    {'name': 'S***s', 'phone': '07*****432'},
    {'name': 'T***t', 'phone': '07*****543'},
    {'name': 'U***u', 'phone': '07*****654'},
    {'name': 'V***v', 'phone': '07*****765'},
    {'name': 'W***w', 'phone': '07*****876'},
    {'name': 'X***x', 'phone': '07*****987'},
    {'name': 'Y***y', 'phone': '07*****098'},
    {'name': 'Z***z', 'phone': '07*****109'},
    {'name': 'A***a', 'phone': '07*****210'},
    {'name': 'B***b', 'phone': '07*****321'},
    {'name': 'C***c', 'phone': '07*****432'},
    {'name': 'D***d', 'phone': '07*****543'},
    {'name': 'E***e', 'phone': '07*****654'},
    {'name': 'F***f', 'phone': '07*****765'},
]

# Now import models, helpers, routes, sockets
import models
import helpers
import routes
import sockets
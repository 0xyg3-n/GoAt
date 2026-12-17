# models.py
from app import db
from datetime import datetime
from flask import request

class User(db.Model):
    __table_args__ = (
        db.Index('ix_user_phone', 'phone'),
        db.Index('ix_user_referral_code', 'referral_code'),
        db.Index('ix_user_created_at', 'created_at'),
        db.Index('ix_user_is_active', 'is_active'),
    )
    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(15), unique=True, nullable=False)
    nickname = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    balance = db.Column(db.Float, default=0.0)
    locked_balance = db.Column(db.Float, default=0.0)
    demo_balance = db.Column(db.Float, default=0.0)
    demo_locked_balance = db.Column(db.Float, default=0.0)
    referral_code = db.Column(db.String(10), unique=True)
    referred_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    total_deposits = db.Column(db.Float, default=0.0)
    is_active = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)
    email_verified = db.Column(db.Boolean, default=False)
    phone_verified = db.Column(db.Boolean, default=False)
    kyc_verified = db.Column(db.Boolean, default=False)
    daily_loss_limit = db.Column(db.Float, default=50000)
    session_timeout = db.Column(db.Integer, default=3600)
    avatar = db.Column(db.String(10), default='👤')

class Round(db.Model):
    __table_args__ = (
        db.Index('ix_round_round_id', 'round_id'),
        db.Index('ix_round_started_at', 'started_at'),
    )
    id = db.Column(db.Integer, primary_key=True)
    round_id = db.Column(db.String(50), unique=True, nullable=False)
    seed_hash = db.Column(db.String(128))
    server_seed = db.Column(db.String(128))
    crash_multiplier = db.Column(db.Float, nullable=False)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    ended_at = db.Column(db.DateTime)

class Bet(db.Model):
    __table_args__ = (
        db.Index('ix_bet_user_id', 'user_id'),
        db.Index('ix_bet_round_id', 'round_id'),
        db.Index('ix_bet_created_at', 'created_at'),
        db.Index('ix_bet_cashed_out_at', 'cashed_out_at'),
    )
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    round_id = db.Column(db.Integer, db.ForeignKey('round.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    auto_cashout = db.Column(db.Float, nullable=True)
    cashed_out_at = db.Column(db.Float, nullable=True)
    payout = db.Column(db.Float, nullable=True)
    is_demo = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Transaction(db.Model):
    __table_args__ = (
        db.Index('ix_transaction_user_id', 'user_id'),
        db.Index('ix_transaction_type', 'type'),
        db.Index('ix_transaction_status', 'status'),
        db.Index('ix_transaction_created_at', 'created_at'),
        db.Index('ix_transaction_reference', 'reference'),
    )
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    type = db.Column(db.String(20))
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='pending')
    reference = db.Column(db.String(100), unique=True)
    provider = db.Column(db.String(20))
    is_demo = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)

class ChatMessage(db.Model):
    __table_args__ = (
        db.Index('ix_chat_user_id', 'user_id'),
        db.Index('ix_chat_timestamp', 'timestamp'),
    )
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message = db.Column(db.String(200))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class AuditLog(db.Model):
    __table_args__ = (
        db.Index('ix_audit_user_id', 'user_id'),
        db.Index('ix_audit_timestamp', 'timestamp'),
    )
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    action = db.Column(db.String(100))
    details = db.Column(db.Text)
    ip = db.Column(db.String(45))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class PasswordReset(db.Model):
    __table_args__ = (
        db.Index('ix_password_reset_token', 'token'),
        db.Index('ix_password_reset_user_id', 'user_id'),
    )
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    token = db.Column(db.String(128), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used = db.Column(db.Boolean, default=False)

def log_audit(user_id, action, details=''):
    log = AuditLog(user_id=user_id, action=action, details=details, ip=request.remote_addr)
    db.session.add(log)
    db.session.commit()
#!/usr/bin/env python3


import os
import time
import threading
from app import app, db, socketio
from models import User
from werkzeug.security import generate_password_hash
import game  # starts the engine thread

if __name__ == '__main__':
    print("Entering main block")
    with app.app_context():
        print("Creating tables...")
        db.create_all()
        print("Tables created")
        admin_phone = os.environ.get("ADMIN_PHONE")
        admin_password = os.environ.get("ADMIN_PASSWORD")
        if admin_phone and admin_password and not User.query.filter_by(phone=admin_phone).first():
            print("Creating specific admin user...")
            admin = User(
                phone=admin_phone,
                nickname="Admin",
                password_hash=generate_password_hash(admin_password),
                is_admin=True,
                phone_verified=True,
                email_verified=True,
                kyc_verified=True,
                avatar='👨'
            )
            db.session.add(admin)
            db.session.commit()
            print("Admin created with given credentials")
        else:
            print("Admin already exists")
    print("Starting socketio server...")
    socketio.run(app, debug=False, host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), use_reloader=False, allow_unsafe_werkzeug=True)
# GOAT AVIATOR

<div align="center">
  <img src="./static/aviator-demo.svg" alt="Animated Aviator game GUI from aviator_2.html" width="800">

  **A real-time crash game experience built with Flask, Socket.IO, Redis, and SQLAlchemy.**

  [![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
  [![Flask](https://img.shields.io/badge/Flask-Web%20App-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
  [![Socket.IO](https://img.shields.io/badge/Socket.IO-Live-010101?logo=socketdotio&logoColor=white)](https://socket.io/)
  [![Redis](https://img.shields.io/badge/Redis-Game%20State-DC382D?logo=redis&logoColor=white)](https://redis.io/)
  [![License](https://img.shields.io/badge/License-Not%20Specified-lightgrey)](./)
</div>

---

## What is GOAT AVIATOR?

GOAT AVIATOR is a full-stack **Aviator-style crash game**. Players place bets during a countdown, watch a live multiplier rise, and choose when to cash out before the round crashes.

The project also includes:

- Live betting and game rounds through WebSockets
- Provably fair HMAC-SHA256 crash point generation
- Separate real and administrator demo balances
- Automatic and manual cash-out handling
- Airtel Money and M-Pesa payment integrations
- Deposit, withdrawal, profile, referral, and admin flows
- Live round history and in-game chat
- Redis-backed round state and SQLAlchemy-persisted transactions
- A responsive dark game interface

> [!IMPORTANT]
> The software can process real-money betting and payment flows. Use it only where legal and deploy responsibly. The demo is intended for authorized testing and educational purposes.

---

## Round experience

The plane takes off, the multiplier climbs, and every player is trying to cash out before the crash.

| Betting phase | Flying phase | Crash phase |
|---|---|---|
| Accept bets for the next round | Stream live multiplier updates | Freeze the round and reveal the crash point |
| Countdown displayed to players | Manual or automatic cash-outs | Update history and start the next round |
| Bets are locked by round | Redis tracks active bets | Database records the final result |

---

## Features

### Game engine

- 10-second betting windows
- Configurable HMAC-SHA256 provably fair rounds
- Live multiplier updates
- Automatic cash-out targets
- Maximum two active bets per user per round
- 50-round in-memory history

### Account and payments

- Phone and password registration
- Password reset flow
- Profile nickname, phone, and avatar editing
- Deposit and withdrawal requests
- Airtel Money and M-Pesa provider support
- Webhook signature verification
- Admin approval tools

### Live experience

- Real-time Socket.IO events
- Multiplier animations
- Round phase announcements
- Live bets and cash-outs
- Chat with automated replies
- Responsive mobile interface

---

## Tech stack

| Area | Technology |
|---|---|
| Backend | Python, Flask |
| Realtime | Flask-SocketIO, Socket.IO |
| Database | SQLAlchemy, PostgreSQL or SQLite |
| Live state | Redis |
| Security | CSRF checks, hashed passwords, session timeout, security headers |
| Frontend | HTML, CSS, JavaScript, Tailwind CSS |
| Payments | Airtel Money and M-Pesa APIs |

---

## Quick start

### 1. Create an environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure the app

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:

```env
SECRET_KEY=replace-with-a-long-random-secret
DATABASE_URL=sqlite:///goat.db
DEV_INSECURE=1
REDIS_URL=redis://localhost:6379/0
```

Never commit `.env` or payment credentials.

### 3. Start Redis

```bash
redis-server
```

### 4. Run the game

```bash
python3 main.py
```

Open `http://127.0.0.1:5000`.

---

## Configuration

Copy `.env.example` and fill in the values for your deployment.

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Flask session and security secret |
| `DATABASE_URL` | PostgreSQL or SQLite connection |
| `REDIS_URL` | Redis server for live round state |
| `ADMIN_PHONE` | Optional initial administrator phone |
| `ADMIN_PASSWORD` | Optional initial administrator password |
| `AIRTEL_*` | Airtel Money API configuration |
| `MPESA_*` | M-Pesa API configuration |
| `PAYMENT_PROVIDER` | `airtel` or `mpesa` |
| `DEV_INSECURE` | Enables local HTTP development; use `0` behind HTTPS |

---

## Production notes

- Use HTTPS and keep `DEV_INSECURE=0`
- Use a strong random `SECRET_KEY`
- Use PostgreSQL and Redis for a deployed instance
- Keep payment credentials in server-side environment variables
- Verify payment webhook signatures
- Configure a production WSGI deployment rather than the development server
- Review responsible-gaming and legal requirements in your target market

---

## Repository structure

```text
app.py        Flask application and provider configuration
game.py       Round engine and crash-point logic
models.py     SQLAlchemy database models
routes.py     HTTP routes and payment endpoints
sockets.py    Socket.IO chat and game events
templates.py  HTML templates and frontend JavaScript
main.py       Application entry point
static/       Images and animated README artwork
```

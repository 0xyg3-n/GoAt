# Goat

A Flask and Socket.IO betting application.

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
redis-server
python3 main.py
```

Configure `.env` with your own database, Redis, payment-provider, and administrator values. Never commit `.env`.

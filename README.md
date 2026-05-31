# 🏦 SecureVault — Redis-Based 2FA Banking Authentication System

A **production-grade Two-Factor Authentication** system for banking applications built with **Flask, Redis, MongoDB (PyMongo), and JWT**.

---

## Architecture

```
User → Flask API → MongoDB (credentials) + Redis (OTP) → JWT (session)
```

### Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Backend | Flask (Python) | REST API + templating |
| Database | MongoDB (PyMongo) | User storage, credentials |
| Cache | Redis | OTP storage with TTL |
| Auth | JWT (PyJWT) | Stateless session tokens |
| Hashing | bcrypt | Passwords + OTPs |
| Email | Flask-Mail / Console | OTP delivery |
| Security | Flask-Limiter, Helmet | Rate limiting, headers |

---

## 🔐 Authentication Flow

```
1. POST /api/register     → Create account (bcrypt password → MongoDB)
2. POST /api/login        → Verify credentials → Generate OTP → Redis + Email
3. POST /api/verify-otp   → Validate OTP → Delete from Redis → Issue JWT
4. GET  /api/profile      → Protected route (JWT required)
5. POST /api/logout       → Clear session
```

---

## 📦 Redis Key Design

| Key | Value | TTL | Purpose |
|-----|-------|-----|---------|
| `otp:{user_id}` | bcrypt hash | 300s (5 min) | OTP storage |
| `otp_attempts:{user_id}` | integer | 300s | Failed attempts |
| `otp_lock:{user_id}` | "1" | 900s (15 min) | Lockout flag |
| `otp_cooldown:{user_id}` | "1" | 60s | Resend cooldown |

---

## ⏱️ Why TTL is Critical in Banking Systems

### What is TTL?
TTL (Time-To-Live) is Redis's native mechanism to automatically expire keys after a set duration. When you `SET key value EX 300`, Redis deletes the key after 300 seconds — no cron jobs, no cleanup code, no manual deletion.

### How Redis Handles Expiration Internally
Redis uses two strategies:
1. **Lazy expiration**: When a key is accessed, Redis checks if it's expired and deletes it.
2. **Active expiration**: Redis periodically samples random keys and deletes expired ones.

This dual approach ensures expired keys are cleaned up efficiently without blocking operations.

### Why This Matters for Banking
- **OTP auto-expires**: Even if the server crashes, OTPs don't linger in memory. A stolen OTP becomes useless after 5 minutes.
- **No cleanup code**: Unlike storing OTPs in MongoDB with timestamps, Redis TTL requires zero application logic for expiration.
- **Atomic operations**: Redis pipelines execute `SET + SET + SET` as a single atomic unit — no race conditions where an OTP exists without its attempt counter.
- **Attack window**: An intercepted OTP has a maximum of 5 minutes before it's gone from Redis permanently.

### Comparison: MongoDB vs Redis for OTP

| Aspect | MongoDB | Redis |
|--------|---------|-------|
| Expiry | Manual (TTL index or cron) | Native TTL, automatic |
| Speed | ~1-5ms reads | ~0.1ms reads |
| Cleanup | `created_at` + background job | Automatic, zero code |
| Atomicity | Requires transactions | Pipeline = atomic |
| Persistence | Disk-based | In-memory (fast) |
| Scaling | Sharding | Replication |

---

## 🛡️ Security Features

### OTP Security
- **Cryptographic generation**: `secrets.randbelow()` (uses `os.urandom`)
- **Bcrypt hashing**: OTP is hashed before Redis storage — even a Redis breach doesn't expose raw codes
- **One-time use**: OTP is deleted immediately after successful validation
- **Brute-force lockout**: 3 failed attempts → 15-minute lock

### Password Security
- **bcrypt with 12 salt rounds**: Resistant to rainbow table and brute-force attacks
- **Strength validation**: Uppercase, lowercase, digit, special character, min 8 chars

### Transport & Session
- **Security headers**: X-Frame-Options, X-Content-Type-Options, XSS Protection, Referrer-Policy
- **JWT tokens**: HS256 signed, 15-minute expiry
- **Rate limiting**: Per-IP, per-endpoint via Flask-Limiter
- **Input sanitization**: HTML entity escaping on all user inputs

### Attack Vector Mitigation

| Attack | Mitigation |
|--------|-----------|
| Brute force | 3-attempt lockout + rate limiting |
| Replay attack | One-time OTP deletion on success |
| Timing attack | bcrypt constant-time comparison |
| Redis breach | OTPs stored as bcrypt hashes |
| Session hijacking | Short JWT expiry (15 min) |
| XSS | Input sanitization + security headers |
| CSRF | SameSite cookie policy |

---

## 🔄 Session-Based vs Token-Based Auth

| Aspect | Session-Based | Token-Based (JWT) |
|--------|--------------|-------------------|
| Storage | Server-side (Redis/DB) | Client-side (cookie/localStorage) |
| Scalability | Requires sticky sessions or shared store | Stateless, any server can validate |
| Revocation | Easy (delete session) | Hard (need blocklist) |
| Overhead | Session lookup on every request | Cryptographic verification |
| This system | — | ✅ JWT with 15-min expiry |

---

## 📐 Horizontal Scaling

```
                    ┌──────────┐
                    │  Nginx   │  (Load Balancer)
                    └────┬─────┘
             ┌───────────┼───────────┐
             │           │           │
        ┌────┴────┐ ┌────┴────┐ ┌────┴────┐
        │ Flask 1 │ │ Flask 2 │ │ Flask 3 │  (Gunicorn workers)
        └────┬────┘ └────┬────┘ └────┬────┘
             │           │           │
        ┌────┴───────────┴───────────┴────┐
        │         Redis (shared)          │  (ElastiCache / Redis Cloud)
        └─────────────────────────────────┘
        ┌─────────────────────────────────┐
        │      MongoDB Atlas (shared)     │  (Replica Set)
        └─────────────────────────────────┘
```

- JWT tokens are stateless → any Flask instance can validate
- Redis is shared → OTP state is consistent across instances
- MongoDB Atlas handles replication automatically

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Redis server running on `localhost:6379`
- MongoDB running on `localhost:27017`

### Installation

```bash
# Clone and enter project
cd "secure otp auth sys nosql"

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env with your settings

# Run the application
python run.py
```

### Access
- Login: http://localhost:5000/login
- Register: http://localhost:5000/register
- Health: http://localhost:5000/health

---

## 📁 Project Structure

```
app/
├── __init__.py          # Flask app factory
├── config/
│   ├── settings.py      # Environment configuration
│   ├── redis_client.py  # Redis with connection pooling
│   └── mongo_client.py  # PyMongo client + indexes
├── models/
│   └── user_model.py    # User CRUD (MongoDB)
├── services/
│   ├── otp_service.py   # OTP generate/validate (Redis)
│   └── auth_service.py  # JWT create/decode/decorator
├── routes/
│   ├── auth_routes.py   # /register, /login, /verify-otp, /profile
│   └── otp_routes.py    # /resend-otp, /otp-status
└── utils/
    ├── mailer.py        # Email/console OTP delivery
    └── security.py      # Input validation
```

---

## 🧪 Testing Scenarios

| # | Scenario | Expected Result |
|---|----------|----------------|
| 1 | Register with valid data | 201 Created, user in MongoDB |
| 2 | Login with valid credentials | OTP generated, stored in Redis, sent to email |
| 3 | Submit correct OTP | 200 OK, JWT returned, OTP deleted from Redis |
| 4 | Submit wrong OTP | 401, attempt counter incremented |
| 5 | Submit wrong OTP 3 times | 403, account locked for 15 minutes |
| 6 | Wait 5+ minutes, submit OTP | 401, "OTP expired" |
| 7 | Resend OTP within 60s | 429, "wait before resending" |
| 8 | Access /api/profile without JWT | 401, "Authentication required" |
| 9 | Access /api/profile with expired JWT | 401, "Token expired" |
| 10 | Register duplicate username | 409 Conflict |

---

## 🏭 Production Deployment

The project includes a complete Docker setup for a perfect out-of-the-box experience.

### Using Docker Compose (Recommended)

This spins up the Flask API, Redis, and MongoDB in isolated, networked containers:

```bash
docker-compose up -d --build
```
- The app will be available at `http://localhost:5000`
- Redis will run on port `6379` with volume persistence
- MongoDB will run on port `27017` with volume persistence

### Manual Deployment

```bash
# Install Gunicorn
pip install gunicorn

# Run with 4 workers
gunicorn -w 4 -b 0.0.0.0:5000 run:app
```
*(Ensure MongoDB and Redis are running locally or update the `.env` URIs).*

---

## 🚀 GitHub + Vercel Deployment

1. Initialize git and create the first commit:

```bash
git init
git add .
git commit -m "Initial commit: secure vault Flask app with GitHub and Vercel configuration"
```

2. Create or connect to a GitHub repository, then add the remote:

```bash
git remote add origin git@github.com:YOUR_USERNAME/YOUR_REPOSITORY.git
```

3. Push to GitHub:

```bash
git push -u origin main
```

4. Deploy to Vercel:

- Create a new Vercel project from this repository.
- Ensure `Python 3.11` is selected.
- Vercel will use `vercel.json` and `api/index.py` as the deployment entrypoint.

> Note: Keep your `REDIS_URL`, `MONGO_URI`, and secret keys in Vercel Environment Variables rather than committing `.env`.

---

**Built with security as the foundation, not an afterthought.**

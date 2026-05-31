"""
Entry point for the Flask application.
Run with: python run.py
Production: gunicorn -w 4 -b 0.0.0.0:5000 run:app
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    print("\n" + "=" * 56)
    print("  [BANK]  Secure Banking 2FA System")
    print("  [API]   Running at http://localhost:5000")
    print("  [AUTH]  Redis OTP | MongoDB Users | JWT Auth")
    print("=" * 56 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=True)

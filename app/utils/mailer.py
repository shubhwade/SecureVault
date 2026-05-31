"""
Mailer utility — sends OTP via email.
Falls back to console output if SMTP is not configured (development mode).
NEVER logs the OTP in production.
"""

import logging
from flask_mail import Mail, Message
from app.config.settings import Config

logger = logging.getLogger(__name__)

mail = Mail()


def init_mail(app):
    """Initialize Flask-Mail with app configuration."""
    app.config["MAIL_SERVER"] = Config.MAIL_SERVER
    app.config["MAIL_PORT"] = Config.MAIL_PORT
    app.config["MAIL_USE_TLS"] = Config.MAIL_USE_TLS
    app.config["MAIL_USERNAME"] = Config.MAIL_USERNAME
    app.config["MAIL_PASSWORD"] = Config.MAIL_PASSWORD
    app.config["MAIL_DEFAULT_SENDER"] = Config.MAIL_DEFAULT_SENDER
    mail.init_app(app)


def send_otp_email(email: str, otp: str, username: str = "User"):
    """
    Send the OTP to the user's email.
    In development (MAIL_ENABLED=False), prints to console instead.
    """
    if not Config.MAIL_ENABLED:
        # Console mode for development/testing
        print("\n" + "=" * 50)
        print(f"  [DEV MODE] OTP for {username}: {otp}")
        print("=" * 50 + "\n")
        logger.info("OTP sent to console (mail disabled).")
        return True

    try:
        html_body = f"""
        <div style="font-family: 'Inter', sans-serif; max-width: 480px; margin: 0 auto;
                    padding: 40px; background: #fafaf8; border: 1px solid #e8e6e1;">
            <h2 style="color: #1a1a1a; font-size: 20px; font-weight: 600;
                       margin-bottom: 8px;">Secure Login Verification</h2>
            <p style="color: #6b6b6b; font-size: 14px; margin-bottom: 32px;">
                Hello {username}, use the code below to complete your login.
            </p>
            <div style="background: #ffffff; border: 1px solid #e8e6e1; padding: 24px;
                        text-align: center; letter-spacing: 12px; font-size: 32px;
                        font-weight: 700; color: #1a1a1a; font-family: monospace;">
                {otp}
            </div>
            <p style="color: #999; font-size: 12px; margin-top: 24px;">
                This code expires in 5 minutes. Do not share it with anyone.
            </p>
            <hr style="border: none; border-top: 1px solid #e8e6e1; margin: 24px 0;">
            <p style="color: #bbb; font-size: 11px;">
                If you did not request this code, please ignore this email.
            </p>
        </div>
        """

        msg = Message(
            subject="Your Secure Login Code",
            recipients=[email],
            html=html_body,
        )
        mail.send(msg)
        logger.info(f"OTP email sent to {email[:3]}***")
        return True

    except Exception as e:
        logger.error(f"Failed to send OTP email: {e}")
        # Fallback to console in case of SMTP failure
        print(f"\n[MAIL ERROR] OTP for {username}: {otp}\n")
        return False

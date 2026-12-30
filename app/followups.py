"""1-hour automated follow-up scheduler & sender (SMTP email + WhatsApp webhook hook)."""
import asyncio
import os
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import FollowUp, User

FOLLOWUP_DELAY_MINUTES = int(os.getenv("FOLLOWUP_DELAY_MINUTES", "60"))


def schedule_followup(db: Session, user: User, service_interest: str = "our services") -> FollowUp:
    scheduled_at = datetime.now(timezone.utc) + timedelta(minutes=FOLLOWUP_DELAY_MINUTES)
    message = (
        f"Hi {user.name}, thanks for signing in at TheCoreTech! "
        f"You were checking {service_interest}. Have questions about pricing, timeline, or custom features? "
        f"Reply to this message or submit your brief at /contact — our team replies within 24 hours."
    )
    fu = FollowUp(
        user_id=user.id,
        user_name=user.name,
        email=user.email,
        phone=user.phone or "",
        channel="email+whatsapp",
        message=message,
        scheduled_at=scheduled_at,
        status="pending",
        note=f"Scheduled for +{FOLLOWUP_DELAY_MINUTES} min after login/signup",
    )
    db.add(fu)
    db.commit()
    db.refresh(fu)
    return fu


def _try_send_smtp_email(to_email: str, subject: str, body: str) -> tuple[bool, str]:
    host = os.getenv("SMTP_HOST", "").strip()
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASS", "").strip()
    port = int(os.getenv("SMTP_PORT", "587"))
    if not (host and user and password):
        return False, "SMTP not configured (set SMTP_HOST/SMTP_USER/SMTP_PASS in .env)"
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = user
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(host, port, timeout=12) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        return True, "Email sent via SMTP"
    except Exception as exc:
        return False, f"SMTP error: {exc}"


def process_due_followups(db: Session, force_all: bool = False) -> int:
    now = datetime.now(timezone.utc)
    query = db.query(FollowUp).filter(FollowUp.status == "pending")
    if not force_all:
        query = query.filter(FollowUp.scheduled_at <= now)
    due = query.all()
    count = 0
    for fu in due:
        ok, info = _try_send_smtp_email(
            fu.email,
            "Quick follow-up from TheCoreTech",
            fu.message,
        )
        fu.sent_at = now
        if ok:
            fu.status = "sent"
            fu.note = info
        else:
            # Mark as logged so it doesn't spam-retry without credentials
            fu.status = "logged"
            fu.note = f"Ready to send (WhatsApp/Phone: {fu.phone or 'N/A'}) — {info}"
        count += 1
    if count:
        db.commit()
    return count


async def followup_worker_loop():
    """Background asyncio task running inside FastAPI lifespan."""
    while True:
        try:
            db = SessionLocal()
            try:
                process_due_followups(db, force_all=False)
            finally:
                db.close()
        except Exception:
            pass
        await asyncio.sleep(60)

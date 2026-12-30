"""1-hour automated follow-up scheduler & enquiry email alerts."""
import asyncio
import os
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import ContactInquiry, FollowUp, User

FOLLOWUP_DELAY_MINUTES = int(os.getenv("FOLLOWUP_DELAY_MINUTES", "60"))
ALERT_EMAIL = os.getenv("CONTACT_EMAIL", "thecoretech.dev@gmail.com")


def schedule_followup(db: Session, user: User, service_interest: str = "our services") -> FollowUp:
    scheduled_at = datetime.now(timezone.utc) + timedelta(minutes=FOLLOWUP_DELAY_MINUTES)
    message = (
        f"Hello {user.name}, thank you for signing in at TheCoreTech. "
        f"You were viewing {service_interest}. If you have any questions about scope or rates, "
        f"reply to this email or contact us at {ALERT_EMAIL} or +91 73200 73117."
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
        return False, "SMTP not configured (set SMTP_HOST, SMTP_USER, SMTP_PASS in .env)"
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


def send_enquiry_alert(inquiry: ContactInquiry) -> tuple[bool, str]:
    """Send new contact enquiry alert to thecoretech.dev@gmail.com when SMTP is configured."""
    body = (
        f"New enquiry received on TheCoreTech:\n\n"
        f"Name: {inquiry.name}\n"
        f"Email: {inquiry.email}\n"
        f"Phone / WhatsApp: {inquiry.phone or 'Not provided'}\n"
        f"Business: {inquiry.company or 'Not provided'}\n"
        f"Service: {inquiry.service_type}\n"
        f"Budget: {inquiry.budget}\n\n"
        f"Message:\n{inquiry.message}\n"
    )
    return _try_send_smtp_email(ALERT_EMAIL, f"New TheCoreTech enquiry from {inquiry.name}", body)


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
            "Follow-up from TheCoreTech",
            fu.message,
        )
        fu.sent_at = now
        if ok:
            fu.status = "sent"
            fu.note = info
        else:
            fu.status = "logged"
            fu.note = f"Queued (Phone/WhatsApp: {fu.phone or 'Not provided'}) - {info}"
        count += 1
    if count:
        db.commit()
    return count


async def followup_worker_loop():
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

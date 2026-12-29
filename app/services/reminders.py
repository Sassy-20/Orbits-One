from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Task
from app.services.whatsapp import send_text

IST = ZoneInfo("Asia/Kolkata")
LEAD = timedelta(minutes=30)   # deadline se kitna pehle reminder
GRACE = timedelta(hours=2)     # 2 ghante se zyada purane tasks par reminder nahi


def run_reminders(db: Session) -> dict:
    now = datetime.now(timezone.utc)

    due = db.scalars(
        select(Task).where(
            Task.status == "pending",
            Task.reminder_sent == False,  # noqa: E712
            Task.deadline.is_not(None),
            Task.deadline <= now + LEAD,
            Task.deadline >= now - GRACE,
        )
    ).all()

    sent = 0
    for t in due:
        when = t.deadline.astimezone(IST).strftime("%d %b, %I:%M %p")
        text = f"Reminder: {t.title}\nDeadline: {when}\nHo jaye to likh dena: ho gaya"
        if send_text(t.user_phone, text):
            t.reminder_sent = True
            db.commit()
            sent += 1

    return {"checked": len(due), "sent": sent}
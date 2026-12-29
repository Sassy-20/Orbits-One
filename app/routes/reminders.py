import hmac

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.services.reminders import run_reminders

router = APIRouter()


@router.post("/internal/reminders/run")
def run(
    x_cron_secret: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """n8n har minute ise chalata hai."""
    if not settings.cron_secret or not x_cron_secret:
        raise HTTPException(status_code=401, detail="Secret chahiye")
    if not hmac.compare_digest(x_cron_secret, settings.cron_secret):
        raise HTTPException(status_code=401, detail="Secret galat hai")
    return run_reminders(db)
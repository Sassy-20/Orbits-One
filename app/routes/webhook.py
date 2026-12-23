import hashlib
import hmac
import json

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from app.config import settings
from app.database import SessionLocal
from app.services.gemini import ask_agent
from app.services.whatsapp import send_text

router = APIRouter()

# Jo message ids process ho chuke hain (Meta kabhi kabhi wahi message dobara bhejta hai)
processed_ids = set()


def valid_signature(raw_body: bytes, header: str | None) -> bool:
    """Check karta hai ki request sach mein Meta ne bheji hai."""
    if not settings.whatsapp_app_secret or not header:
        return False
    expected = "sha256=" + hmac.new(
        settings.whatsapp_app_secret.encode(), raw_body, hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, header)


@router.get("/webhook")
def verify(
    mode: str = Query(None, alias="hub.mode"),
    token: str = Query(None, alias="hub.verify_token"),
    challenge: str = Query(None, alias="hub.challenge"),
):
    """Meta pehli baar ye check karta hai ki ye server aapka hi hai."""
    if mode == "subscribe" and token == settings.verify_token:
        return PlainTextResponse(challenge)
    raise HTTPException(status_code=403, detail="Verify token galat hai")


def process_message(msg: dict) -> None:
    """Ek message ko AI se guzaar kar jawab bhejta hai (background mein chalta hai)."""
    phone = msg["from"]

    if msg.get("type") != "text":
        send_text(phone, "Abhi main sirf text message samajhta hoon.")
        return

    text = msg["text"]["body"]
    db = SessionLocal()
    try:
        reply = ask_agent(db, phone, text)
    except Exception as e:
        print("Agent error:", e)
        reply = "Kuch gadbad ho gayi, thodi der baad dobara try karein."
    finally:
        db.close()

    send_text(phone, reply)


@router.post("/webhook")
async def receive(request: Request, background: BackgroundTasks):
    raw = await request.body()

    if not valid_signature(raw, request.headers.get("x-hub-signature-256")):
        raise HTTPException(status_code=401, detail="Signature galat hai")

    data = json.loads(raw)
    for entry in data.get("entry", []):
        for change in entry.get("changes", []):
            for msg in change.get("value", {}).get("messages", []):
                msg_id = msg.get("id")
                if msg_id in processed_ids:
                    continue
                processed_ids.add(msg_id)
                background.add_task(process_message, msg)

    return {"status": "ok"}
import httpx

from app.config import settings


def send_text(to: str, body: str) -> bool:
    """User ko WhatsApp par text bhejta hai. Gaya to True, nahi gaya to False."""
    url = (
        f"https://graph.facebook.com/{settings.whatsapp_api_version}"
        f"/{settings.whatsapp_phone_id}/messages"
    )
    headers = {"Authorization": f"Bearer {settings.whatsapp_token}"}
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": body},
    }
    try:
        r = httpx.post(url, json=payload, headers=headers, timeout=15)
        if r.status_code >= 400:
            print("WhatsApp send error:", r.status_code, r.text)
            return False
        return True
    except httpx.HTTPError as e:
        print("WhatsApp network error:", e)
        return False
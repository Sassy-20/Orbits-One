import time
from datetime import datetime
from zoneinfo import ZoneInfo

from google import genai
from google.genai import errors, types
from sqlalchemy.orm import Session

from app.config import settings
from app.services.tasks import make_tools

client = genai.Client(
    api_key=settings.gemini_api_key,
    http_options=types.HttpOptions(
        timeout=20000,  # 20 second (milliseconds mein)
        retry_options=types.HttpRetryOptions(attempts=1),  # SDK apna retry na kare
    ),
)

# Pehle tez wala model, na chale to agla
MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]


def system_prompt() -> str:
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    return f"""Tum "WhatsApp AI Bot" ho, ek task manager assistant.
Abhi ka samay: {now:%Y-%m-%d %H:%M, %A} (India).

Niyam:
- User Hindi, English ya Hinglish mein likhega. Usi style mein chhota jawab do.
- Task banana ho to add_task use karo. "kal", "shaam 5 baje" jaise shabdon ko upar ke samay ke hisaab se YYYY-MM-DD HH:MM mein badlo.
- Time na bataya ho to deadline None rakho, aur pooch lo ki kab tak chahiye.
- Pending tasks dekhne ke liye list_tasks, khatam karne ke liye complete_task use karo.
- Task ka koi bhi data apni taraf se mat banao, hamesha tools se lo.
- Jawab WhatsApp ke liye likho: bold ke liye sirf ek *star* use karo, ** aur # headings kabhi nahi.
"""


def ask_agent(db: Session, user_phone: str, user_message: str) -> str:
    config = types.GenerateContentConfig(
        system_instruction=system_prompt(),
        tools=make_tools(db, user_phone),
    )

    for model in MODELS:
        for attempt in range(2):
            start = time.time()
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=user_message,
                    config=config,
                )
                print(f"{model}: {time.time() - start:.1f} sec mein jawab aaya")
                return response.text or "Maaf kijiye, main samajh nahi paaya."
            except errors.APIError as e:
                print(f"{model}: error {e.code} ({time.time() - start:.1f} sec baad)")
                if e.code >= 500:
                    # Google ka server busy: ek baar chhota wait karke dobara
                    time.sleep(1)
                    continue
                if e.code in (404, 429):
                    # Model band hai ya quota khatam: wait ka fayda nahi, seedha agla model
                    break
                raise  # galat API key jaisi asli galti chhupani nahi hai

    return "Abhi AI server busy hai, thodi der baad try karein."
from fastapi import Depends, FastAPI
from sqlalchemy.orm import Session

from app.database import get_db
from app.routes import reminders, webhook
from app.schemas import ChatRequest, ChatResponse
from app.services.gemini import ask_agent

app = FastAPI(title="WhatsApp AI Bot")
app.include_router(webhook.router)
app.include_router(reminders.router)


@app.get("/")
def home():
    return {"status": "WhatsApp AI Bot chal raha hai"}


@app.post("/chat", response_model=ChatResponse)
def chat(body: ChatRequest, db: Session = Depends(get_db)):
    return {"reply": ask_agent(db, body.phone, body.message)}
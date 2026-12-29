# Orbits One – WhatsApp AI Task Management Agent

Orbits One is an AI-powered task management agent that works through WhatsApp. It understands messages in Hindi, English, and Hinglish, creates tasks, extracts deadlines, and sends automatic WhatsApp reminders.

For example, you can send a message like:

*"bhai kal shaam 5 baje report bhej dena"*

The agent understands the request, saves the task in PostgreSQL, and automatically checks when a reminder is due.

**Demo:** [Watch the 2-minute demo](https://drive.google.com/file/d/1EeK9_9t2YF0WbBfpI2spPRgdKf_80wUn/view?usp=drivesdk)

## Features

- Understands free-form Hindi, English, and Hinglish messages.
- Creates tasks and extracts deadlines from natural language.
- Lists pending tasks and marks completed tasks.
- Sends automatic WhatsApp reminders for upcoming deadlines.
- Keeps users' tasks separate using their WhatsApp phone numbers.
- Uses message IDs to avoid processing duplicate webhook deliveries.

## How It Works

```text
You (WhatsApp)
      |
      v
Meta WhatsApp Cloud API
      |
      v
POST /webhook (FastAPI)
      |
      | Verifies Meta webhook signature
      v
Gemini AI (Function Calling)
      |
      | Selects a tool:
      | add_task / list_tasks / complete_task
      v
PostgreSQL Database
      |
      v
WhatsApp Reply


Automatic Reminder Workflow:

n8n (runs every 1 minute)
      |
      v
POST /internal/reminders/run
      |
      | Checks tasks due within the next 30 minutes
      | and not yet reminded
      v
WhatsApp Reminder
      |
      v
reminder_sent = true
```

## Why Is It an AI Agent and Not Just a Chatbot?

Orbits One does more than generate text responses.

Gemini uses function calling to choose which Python function should execute based on the user's message:

- `add_task` – Creates a new task.
- `list_tasks` – Retrieves the user's tasks.
- `complete_task` – Marks a task as completed.

The backend executes the selected function against the PostgreSQL database and uses the result to generate a response.

### Important Design Decisions

- **User data isolation:** The user's WhatsApp phone number is taken from the incoming webhook and passed to the task functions by the backend. The AI does not choose the user ID.
- **Webhook handling:** The webhook acknowledges incoming requests quickly, while message processing runs in the background.
- **Duplicate protection:** Message IDs are tracked to avoid processing the same webhook delivery more than once. The current tracking is in memory and resets when the server restarts.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| FastAPI and Uvicorn | Backend API and webhook server |
| Gemini API | AI understanding and function calling |
| WhatsApp Business Cloud API | Sending and receiving WhatsApp messages |
| PostgreSQL | Database |
| SQLAlchemy | Database ORM |
| Alembic | Database migrations |
| Pydantic | Configuration and request validation |
| HTTPX | WhatsApp API requests |
| n8n | Automatic reminder scheduling |
| ngrok | Exposing the local backend to Meta during development |

## Project Structure

```text
Orbits-One/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── security.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── webhook.py
│   │   ├── tasks.py
│   │   └── reminders.py
│   └── services/
│       ├── __init__.py
│       ├── gemini.py
│       ├── tasks.py
│       ├── whatsapp.py
│       └── reminders.py
├── alembic/
├── n8n/
├── tests/
│   └── test_tasks.py
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Setup and Installation

### Prerequisites

- Python 3.11+
- PostgreSQL
- Node.js and npm
- Gemini API key
- Meta Developer account with a WhatsApp app
- ngrok

### 1. Clone the Repository

```powershell
git clone https://github.com/Sassy-20/Orbits-One.git
cd Orbits-One
```

### 2. Create and Activate Virtual Environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

### 3. Create PostgreSQL Database

Create an empty PostgreSQL database named:

```text
whatsapp_bot
```

### 4. Configure Environment Variables

Copy `.env.example` to `.env` and configure the required values.

| Variable | Description |
|---|---|
| `GEMINI_API_KEY` | Gemini API key from Google AI Studio |
| `DATABASE_URL` | PostgreSQL connection URL |
| `WHATSAPP_TOKEN` | Meta WhatsApp access token |
| `WHATSAPP_PHONE_ID` | WhatsApp phone number ID |
| `WHATSAPP_APP_SECRET` | Meta application secret |
| `WHATSAPP_API_VERSION` | WhatsApp API version |
| `VERIFY_TOKEN` | Webhook verification token |
| `CRON_SECRET` | Secret used to authenticate n8n reminder requests |

**Important:** Never commit your `.env` file or expose API keys and access tokens publicly.

### 5. Run Database Migrations

```powershell
alembic upgrade head
```

### 6. Start FastAPI Server

```powershell
uvicorn app.main:app --reload
```

Open the API documentation:

```text
http://127.0.0.1:8000/docs
```

### 7. Connect WhatsApp Using ngrok

Start ngrok in another terminal:

```powershell
ngrok http 8000
```

Configure the webhook in your Meta Developer dashboard:

- Callback URL: `https://YOUR_NGROK_URL/webhook`
- Verify Token: The same value configured in `VERIFY_TOKEN`.
- Subscribe to the `messages` webhook field.

Add an allowed recipient number in the WhatsApp API Setup and send a test message.

### 8. Configure Automatic Reminders Using n8n

Start n8n:

```powershell
npx n8n
```

Create a workflow with:

1. Schedule Trigger – Every 1 minute.
2. HTTP Request – Calls the backend reminder endpoint.

HTTP Request configuration:

| Setting | Value |
|---|---|
| Method | POST |
| URL | `http://127.0.0.1:8000/internal/reminders/run` |
| Header | `X-Cron-Secret` |
| Header Value | Your configured `CRON_SECRET` |

Activate the workflow to enable automatic reminder checks.

## Try It

Send messages to your WhatsApp bot:

```text
bhai kal shaam 5 baje report bhej dena

mere pending kaam batao

report wala ho gaya

5 minute baad paani peena yaad dilana
```

The n8n workflow checks the database every minute for tasks whose deadlines are within the next 30 minutes and whose reminders have not been sent.

## Known Limitations

- **WhatsApp messaging window:** Free-form business messages are generally allowed within 24 hours of the user's last message. Outside this window, approved message templates are required.
- **Temporary access token:** The Meta test access token expires and needs to be renewed. A permanent system-user token is needed for production use.
- **Local execution:** The backend, ngrok, and n8n need to be running for the current setup to work.
- **In-memory duplicate tracking:** Duplicate message tracking resets when the backend restarts. Redis can provide persistent tracking.
- **Text-only support:** Other message types are not currently supported.
- **Gemini API limits:** Usage can be affected by API rate limits and quotas.

## Future Improvements

- [ ] Redis-based duplicate message protection and caching.
- [ ] JWT authentication and API rate limiting.
- [ ] Structured logging and expanded automated tests.
- [ ] Docker-based deployment and cloud hosting.
- [ ] Permanent WhatsApp access token and approved template reminders.
- [ ] Hindi voice-note support.
- [ ] Retrieval-Augmented Generation (RAG) for document-based answers.
- [ ] LangGraph for advanced multi-step agent workflows.

## Author

**Sakshi Patel**

B.Tech – Computer Science and Engineering, 3rd Year  
Oriental University, Indore

GitHub: https://github.com/Sassy-20

LinkedIn: https://www.linkedin.com/in/sakshi-patel-4691b03b7?utm_source=share_via&utm_content=profile&utm_medium=member_android.
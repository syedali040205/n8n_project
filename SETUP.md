# Autonomous AI Workflow Automation Agent

Natural language to automated workflows — powered by Google ADK (Gemini) + n8n.

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- [Git](https://git-scm.com/) (optional, for version control)
- A Google AI API key from [Google AI Studio](https://aistudio.google.com/apikey)

## Quick Start (Docker)

### 1. Configure Environment

```bash
cp .env.example .env
```

Open `.env` and fill in the required values:

| Variable | Required | Description |
|----------|----------|-------------|
| `API_KEY` | Yes | Any secure random string (used to authenticate API requests) |
| `GOOGLE_API_KEY` | Yes | Your Google AI / Gemini API key |
| `N8N_API_KEY` | Yes | Set after first n8n login (see step 3) |
| `SMTP_HOST` | No | SMTP server (default: smtp.gmail.com) |
| `SMTP_PORT` | No | SMTP port (default: 587) |
| `SMTP_USER` | No | Email address for sending notifications |
| `SMTP_PASSWORD` | No | Email app password ([Gmail guide](https://support.google.com/accounts/answer/185833)) |
| `EMAIL_FROM` | No | Sender email address |
| `TELEGRAM_BOT_TOKEN` | No | Telegram bot token from [@BotFather](https://t.me/BotFather) |
| `TELEGRAM_DEFAULT_CHAT_ID` | No | Your Telegram chat ID |

### 2. Start All Services

```bash
docker compose up --build
```

This starts three containers:

| Service | URL | Description |
|---------|-----|-------------|
| **API** | http://localhost:8000 | FastAPI backend + dashboard |
| **n8n** | http://localhost:5678 | Workflow automation engine |
| **PostgreSQL** | localhost:5432 | Database |

### 3. Set Up n8n API Key

1. Open http://localhost:5678
2. Create your n8n owner account (first-time setup)
3. Go to **Settings → API → Create API Key**
4. Copy the key and paste it into `.env` as `N8N_API_KEY`
5. Restart the API service:

```bash
docker compose restart api
```

### 4. Run Database Migrations

```bash
docker compose exec api alembic upgrade head
```

> If this is your first run and you haven't generated migrations yet:
> ```bash
> docker compose exec api alembic revision --autogenerate -m "initial"
> docker compose exec api alembic upgrade head
> ```

### 5. Open the Dashboard

Go to **http://localhost:8000**

1. Enter your `API_KEY` in the API Key field
2. Type a natural language command, e.g.:
   - `Find latest AI news and summarize it`
   - `Search for Python job openings`
   - `Monitor Bitcoin price`
3. (Optional) Select a notification channel and enter a recipient
4. Click **Run Task**

## Local Development (Without Docker)

### 1. Install Python Dependencies

```bash
pip install -e ".[dev]"
```

### 2. Start PostgreSQL and n8n Separately

```bash
# Start only postgres and n8n via Docker
docker compose up postgres n8n -d
```

### 3. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and set `DATABASE_URL` to point to localhost:

```
DATABASE_URL=postgresql+asyncpg://agent:agent@localhost:5432/agent
N8N_BASE_URL=http://localhost:5678
```

### 4. Run Migrations

```bash
alembic upgrade head
```

### 5. Start the API Server

```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

## Running Tests

```bash
pip install -e ".[dev]" aiosqlite
pytest tests/ -v
```

Tests use SQLite in-memory, so no database setup is needed.

## API Usage

All endpoints (except `/health`) require the `X-API-Key` header.

### Submit a Task

```bash
curl -X POST http://localhost:8000/api/tasks \
  -H "Content-Type: application/json" \
  -H "X-API-Key: YOUR_API_KEY" \
  -d '{
    "input": "Find latest AI news and send me a summary",
    "notification_channel": "email",
    "notification_recipient": "you@example.com"
  }'
```

### List Tasks

```bash
curl http://localhost:8000/api/tasks \
  -H "X-API-Key: YOUR_API_KEY"
```

### Get Task Status

```bash
curl http://localhost:8000/api/tasks/{task_id} \
  -H "X-API-Key: YOUR_API_KEY"
```

### Health Check

```bash
curl http://localhost:8000/health
```

### Swagger Docs

Interactive API docs available at http://localhost:8000/docs

## Project Structure

```
AGENT/
├── docker-compose.yml          # All services (api, n8n, postgres)
├── Dockerfile                  # API container image
├── .env.example                # Environment variable template
├── pyproject.toml              # Python dependencies and config
├── alembic.ini                 # Database migration config
├── alembic/                    # Migration scripts
├── src/
│   ├── main.py                 # FastAPI app entrypoint
│   ├── config.py               # Settings (loaded from .env)
│   ├── database.py             # Async SQLAlchemy setup
│   ├── models.py               # Task and Notification DB models
│   ├── schemas.py              # Request/response validation
│   ├── auth.py                 # API key authentication
│   ├── middleware.py            # Rate limiting + request logging
│   ├── worker.py               # Background task pipeline
│   ├── api/
│   │   ├── routes_tasks.py     # Task CRUD endpoints
│   │   ├── routes_workflows.py # Workflow status endpoint
│   │   └── routes_health.py    # Health check endpoint
│   ├── agent/
│   │   ├── planner.py          # ADK agent — NL → task plan
│   │   ├── workflow_builder.py # Plan → n8n workflow JSON
│   │   └── tools.py            # Agent tools (web search, fetch)
│   ├── n8n/
│   │   ├── client.py           # n8n REST API client
│   │   └── templates.py        # Workflow node builders
│   └── notifications/
│       ├── email.py            # SMTP email sender
│       └── telegram.py         # Telegram Bot sender
├── static/                     # Frontend dashboard
│   ├── index.html
│   ├── app.js
│   └── style.css
└── tests/                      # Test suite
    ├── conftest.py
    ├── test_api.py
    ├── test_agent.py
    └── test_n8n_client.py
```

## How It Works

```
User Input ("Find AI news and email summary")
    │
    ▼
FastAPI creates Task (status: pending)
    │
    ▼
Background Worker picks up task
    │
    ▼
ADK Agent (Gemini) decomposes into steps:
  1. Search for AI news
  2. Process and summarize
  3. Send email notification
    │
    ▼
Workflow Builder converts plan → n8n workflow JSON
    │
    ▼
n8n Client creates + executes workflow
    │
    ▼
Notification sent (Email / Telegram)
    │
    ▼
Task marked completed with results
```

## Stopping Services

```bash
docker compose down
```

To also remove stored data (database + n8n workflows):

```bash
docker compose down -v
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| `401 Unauthorized` on API calls | Check that `X-API-Key` header matches `API_KEY` in `.env` |
| n8n health shows `unreachable` | Ensure n8n container is running: `docker compose ps` |
| Task stuck in `planning` | Check `GOOGLE_API_KEY` is valid and has quota |
| Email not sending | Verify SMTP credentials; for Gmail use an App Password |
| Telegram not sending | Verify bot token and chat ID; send `/start` to your bot first |

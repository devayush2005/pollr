# Pollr — Online Poll Platform

A full-stack web application for creating polls, collecting votes, and visualizing results in real time.

**Tech Stack:** FastAPI · Supabase · Vanilla JS · HTML/CSS

---

## Features

- User authentication (JWT via Supabase Auth)
- Create polls with multiple options
- One-vote-per-user enforcement
- Real-time result dashboards with bar + donut charts
- RESTful API with OpenAPI docs at `/docs`

---

## Project Structure

```
pollr/
├── backend/
│   ├── main.py              # FastAPI app entry point
│   ├── config.py            # Environment config
│   ├── database.py          # Supabase client
│   ├── dependencies.py      # Auth dependencies
│   ├── routers/
│   │   ├── auth.py          # /auth endpoints
│   │   ├── polls.py         # /polls endpoints
│   │   └── votes.py         # /votes endpoints
│   ├── models/
│   │   └── schemas.py       # Pydantic models
│   └── middleware/
│       └── cors.py          # CORS config
├── frontend/
│   ├── templates/
│   │   └── index.html       # Main SPA shell
│   └── static/
│       ├── css/style.css
│       └── js/app.js
├── tests/
│   ├── test_polls.py
│   └── test_votes.py
├── supabase_schema.sql      # DB schema to run in Supabase SQL editor
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/pollr.git
cd pollr
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Fill in your Supabase URL and keys
```

### 3. Set up Supabase

1. Create a project at [supabase.com](https://supabase.com)
2. Open the SQL Editor and run `supabase_schema.sql`
3. Copy your **Project URL** and **anon key** into `.env`

### 4. Run the app

```bash
uvicorn backend.main:app --reload
```

Visit `http://localhost:8000` — API docs at `http://localhost:8000/docs`

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register new user |
| POST | `/auth/login` | Login, returns JWT |
| GET | `/polls` | List all polls |
| POST | `/polls` | Create a poll |
| GET | `/polls/{id}` | Get poll + results |
| DELETE | `/polls/{id}` | Delete own poll |
| POST | `/votes` | Cast a vote |
| GET | `/votes/stats/{poll_id}` | Vote statistics |

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Deployment

The app is deployable to **Railway**, **Render**, or **Fly.io**. Set the same `.env` variables in your hosting dashboard and point the start command to:

```
uvicorn backend.main:app --host 0.0.0.0 --port $PORT
```

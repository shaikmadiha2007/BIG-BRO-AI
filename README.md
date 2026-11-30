# BIG BRO AI – Student Opportunity & Safety Assistant

Voice-first guidance for scholarships, exams and opportunities in English / Hindi / Telugu / Urdu.

## Run (one command)
```
docker compose up --build
```
Open **http://localhost:3000** → login with any username/password.

No Docker? Install Python 3.10+ and run `./run-local.sh` (Windows: `run-local.bat`) → http://localhost:3000.
No pip install is needed (backend uses only the Python standard library).

## No secret keys needed
The app starts and works without any key or `.env`. If `GEMINI_API_KEY` is not set, open-ended questions
show a "key not set" note; scholarship / exam answers are rule-based and always work.
To enable Gemini: copy `.env.example` to `.env`, set `GEMINI_API_KEY`, restart.

## Features
- Voice assistant (browser Web Speech API – use Chrome on localhost) + text chat, 4 languages, 🔊 read aloud
- Scholarship search with filters (category/state), step-by-step application process, document checklist
- Application tracker saved per user in SQLite (survives restarts)
- Chat history saved per user

## Structure
- `frontend/` – static UI (`public/index.html`, `src/` JS modules + CSS), same look as the original prototype
- `backend/app/` – API (`api/`), auth, opportunities, tracker, ai (assistant + optional Gemini), database (SQLite), data (JSON)
- `docker/`, `docker-compose.yml` – container setup (port 3000)
- Other folders (monitoring-engine, ai-engine, notifications, admin-panel…) are the roadmap for the finale.

## API
`POST /api/auth/login` · `GET /api/scholarships?q=&cat=&state=` · `GET/POST/PUT /api/tracker` · `POST /api/chat` · `GET /api/chat/history` · `GET /api/health`

Note: scholarship deadlines are sample data – always verify on the official portal.

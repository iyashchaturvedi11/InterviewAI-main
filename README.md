# InterviewAI — From Scratch

A clean AI-powered mock interview application built with:

- **Frontend:** Next.js + React
- **Backend:** FastAPI
- **Database:** SQLite + SQLAlchemy
- **AI:** Gemini API (optional)
- **Interview transport:** WebSocket
- **Resume parsing:** PDF / DOCX / TXT / MD

## Why this version is easier to run

The original project used PostgreSQL and multiple AI/RAG components before the basic request flow was stable.

This version starts with SQLite and has a deterministic fallback when `GEMINI_API_KEY` is missing. That means you can run and test the complete interview flow first, then add Gemini.

## Project structure

```text
interviewai/
├── backend/
│   ├── main.py
│   ├── ai_service.py
│   ├── database.py
│   ├── models.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── app/
│   │   ├── page.js
│   │   ├── globals.css
│   │   ├── layout.js
│   │   ├── interview/[sessionId]/page.js
│   │   └── dashboard/[sessionId]/page.js
│   ├── package.json
│   └── .env.local.example
└── README.md
```

## 1. Backend

Open a terminal:

```bash
cd backend
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install:

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env`.

For the first run you can leave `GEMINI_API_KEY` empty.

Start:

```bash
python -m uvicorn main:app --reload
```

Backend:

```text
http://localhost:8000
```

Swagger API docs:

```text
http://localhost:8000/docs
```

Health check:

```text
http://localhost:8000/health
```

## 2. Frontend

Open another terminal:

```bash
cd frontend
npm install
```

Copy:

```text
.env.local.example
```

to:

```text
.env.local
```

Then:

```bash
npm run dev
```

Open:

```text
http://localhost:3000
```

## 3. Enable Gemini

Create a Gemini API key and put it in:

```env
GEMINI_API_KEY=your_key_here
```

Restart FastAPI.

Without the key, the app still works using fallback questions and a simple evaluation system. With Gemini, questions and evaluations become AI-generated.

## Interview flow

```text
Resume upload
     ↓
Resume text extraction
     ↓
Skill extraction
     ↓
Personalized questions
     ↓
WebSocket interview
     ↓
Answer evaluation
     ↓
Answers saved to SQLite
     ↓
Final feedback
     ↓
Dashboard
```

## Important production upgrades

For a production deployment, add:

1. User authentication
2. PostgreSQL
3. Redis / background jobs
4. Object storage for resumes
5. Rate limiting
6. Speech-to-text for voice answers
7. RAG over resume/project information
8. Proper AI observability and evaluation
9. Secure secret management
10. HTTPS + WSS

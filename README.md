# EduDiscover AI

EduDiscover AI is a GenAI-powered learning discovery app. This repository is set up as a simple full-stack MVP with:

- `frontend/`: React client
- `backend/`: Flask API

## Phase 1 Scope

This scaffold includes:

- Flask backend with CORS enabled
- Firecrawl-ready `POST /api/search` endpoint
- React frontend with a simple search experience
- Shared environment examples

## Project Structure

```text
EduDiscover AI/
├── backend/
│   ├── app/
│   │   ├── routes/
│   │   ├── __init__.py
│   │   └── config.py
│   ├── .env.example
│   ├── requirements.txt
│   └── run.py
└── frontend/
    ├── src/
    ├── .env.example
    ├── index.html
    ├── package.json
    └── vite.config.js
```

## Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python run.py
```

The backend runs on `http://localhost:5000`.

## Frontend Setup

Use `npm.cmd` on PowerShell systems where `npm.ps1` is blocked by execution policy.

```bash
cd frontend
npm.cmd install
copy .env.example .env
npm.cmd run dev
```

The frontend runs on `http://localhost:5173`.

## Current API Contract

`POST /api/search`

Request:

```json
{
  "topic": "Machine Learning Basics"
}
```

Response:

```json
{
  "topic": "Machine Learning Basics",
  "resources": [
    {
      "title": "Placeholder Resource 1",
      "url": "https://example.com/resource-1"
    }
  ],
  "summary": "Placeholder summary.",
  "key_points": [
    "Placeholder point 1"
  ],
  "related_topics": [
    "Placeholder related topic"
  ],
  "recent_searches": [
    "Machine Learning Basics"
  ]
}
```

## Next Phase

Phase 2 now includes Firecrawl-backed resource discovery with a local fallback when the API key is missing or the request fails.

Phase 3 adds Gemini-powered structured generation for:

- summary
- key points
- related topics

Phase 4 adds persistent recent-search memory for the "Continue Learning" section.

Phase 5 adds lightweight personalization on top of that memory:

- recent searches are returned as personalized continue-learning items
- revisited topics are labeled differently from one-off topics
- related topics and continue-learning items can trigger new searches directly

## Firecrawl Notes

The backend is wired for Firecrawl's official search API:

- endpoint: `https://api.firecrawl.dev/v2/search`
- auth header: `Authorization: Bearer <FIRECRAWL_API_KEY>`
- scrape mode: markdown content requested via `scrapeOptions.formats`

If `FIRECRAWL_API_KEY` is not set, the backend falls back to local placeholder resources so the frontend remains usable during development.

## Gemini Notes

The backend is wired for Gemini's `generateContent` API using structured JSON output:

- base URL: `https://generativelanguage.googleapis.com/v1beta/models`
- model default: `gemini-2.5-flash`
- auth header: `x-goog-api-key: <GEMINI_API_KEY>`
- structured output: `generationConfig.responseMimeType=application/json`

If `GEMINI_API_KEY` is not set, the backend falls back to local summary placeholders so the UI still works while you finish setup.

## Memory Notes

The MVP now persists recent searches through a backend memory service and exposes them at:

- `GET /api/history`
- `POST /api/search`

Current behavior:

- searches are stored in a local JSON file so history survives restarts
- the frontend loads history on page load for the "Continue Learning" section
- repeated searches are surfaced as stronger continue-learning recommendations
- the current MVP uses the local JSON memory adapter for recent-search persistence

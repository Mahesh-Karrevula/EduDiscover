# EduDiscover AI - Full Project Presentation Outline

## 1) Project Overview

### Project Name
EduDiscover AI

### Problem Statement
Students usually waste time switching between search engines, random articles, and long videos before they get a clear understanding of a topic. EduDiscover AI solves this by giving:
- curated resources
- AI summary
- related next topics
- persistent learning memory
- topic-level follow-up chat
- study plan generation

### Core Goal of MVP
Build a working GenAI web app where a student enters a topic and quickly gets:
- relevant study resources
- concise summary and key points
- related concepts to continue learning
- personalized memory trail for revisits

### Current Stage
This is a fully working MVP with a polished frontend and live-ready backend integrations.

---

## 2) Tech Stack

### Frontend
- React (Vite)
- Custom CSS (responsive, sidebar dashboard UI)

### Backend
- Flask
- Flask-CORS
- Requests
- FastMCP (tool orchestration layer)

### AI + Retrieval
- Firecrawl Search API (resource discovery)
- Gemini `generateContent` API (primary generation)
- OpenRouter Chat Completions API (automatic fallback generation when Gemini is unavailable)

### Memory Layer
- Local JSON-based memory adapter (persistent across restarts)
- Memento credentials are supported in config, but current app-facing persistence path is local JSON

### MCP Orchestration
- FastMCP server with tool registrations for:
  - resource search
  - summary/related generation
  - study plan generation
  - topic chat generation
  - memory read/write/management
- Flask routes call MCP tools (not direct service calls) through an MCP client wrapper

---

## 3) High-Level Architecture

```text
Frontend (React) 
   -> Backend API (Flask)
      -> MCP Client
         -> FastMCP Tool Server
            -> Firecrawl (resource retrieval)
            -> Gemini (primary generation)
            -> OpenRouter (fallback generation)
            -> Memory Service (local JSON persistence)
```

### Data Strategy
- `POST /api/search` can serve **live** or **memory-cached** response.
- `llm_status` reports actual generation path:
  - `live` (Gemini)
  - `live-openrouter` (OpenRouter fallback)
  - `fallback` (local placeholders)
- Memory snapshots preserve:
  - summary payload
  - resources
  - related topics
  - saved study plan
  - chat history

---

## 4) Folder Directory (Detailed)

## Root
- `README.md` - initial setup notes (older phases, less up-to-date than this file)
- `PROJECT_PRESENTATION_OUTLINE.md` - this final presentation doc
- `backend/` - Flask app
- `frontend/` - React app

## `backend/`
- `.env` - runtime secrets/config
- `requirements.txt` - python dependencies
- `run.py` - app entrypoint
- `mcp_server.py` - MCP server runner for tool registration verification
- `data/` - persistent memory JSON files
- `app/` - main backend package

## `backend/app/`
- `__init__.py` - Flask app factory, CORS setup, route registration
- `config.py` - environment config parsing
- `routes/search.py` - all API endpoints (search, study plan, chat, memory management)
- `mcp/server.py` - FastMCP tool definitions
- `mcp/client.py` - MCP client used by Flask routes
- `mcp/fastmcp_compat.py` - runtime bridge to real FastMCP (with local compatibility fallback)
- `services/firecrawl_service.py` - Firecrawl integration + fallback resources
- `services/gemini_service.py` - Gemini primary + OpenRouter fallback + local placeholder fallback
- `services/memory_service.py` - JSON memory persistence, cache matching, topic actions
- `prompts/summary_prompt.py` - learning-level summary prompt template
- `prompts/study_plan_prompt.py` - study plan prompt template
- `prompts/chat_prompt.py` - contextual topic chat prompt template

## `frontend/`
- `src/main.jsx` - React bootstrap
- `src/App.jsx` - main app UI and interactions
- `src/api.js` - backend API client
- `src/styles.css` - full visual system + responsive behavior
- `vite.config.js` - frontend build config
- `dist/` - production build output

---

## 5) Configuration and Environment Variables

From `backend/app/config.py`:
- `PORT` (default `5000`)
- `FRONTEND_ORIGIN` (default `http://localhost:5173`)
- `FIRECRAWL_API_KEY`
- `FIRECRAWL_API_URL` (default `https://api.firecrawl.dev/v2/search`)
- `FIRECRAWL_TIMEOUT_MS`
- `FIRECRAWL_MAX_RESULTS`
- `GEMINI_API_KEY`
- `GEMINI_MODEL` (default `gemini-2.5-flash`)
- `GEMINI_API_BASE_URL`
- `GEMINI_TIMEOUT_MS`
- `GEMINI_CONNECT_TIMEOUT_MS`
- `GEMINI_MAX_RETRIES`
- `GEMINI_RETRY_BACKOFF_MS`
- `OPENROUTER_API_KEY`
- `OPENROUTER_MODEL` (default `openai/gpt-4o-mini`)
- `OPENROUTER_API_BASE_URL`
- `OPENROUTER_TIMEOUT_MS`
- `OPENROUTER_APP_TITLE`
- `OPENROUTER_HTTP_REFERER`
- `MEMENTO_API_KEY` (currently not primary memory path)
- `MEMENTO_BASE_URL`
- `SEARCH_HISTORY_LIMIT`
- `SEARCH_HISTORY_FILE`

Frontend:
- `VITE_API_BASE_URL` (default `http://localhost:5000`)

---

## 6) Implemented Features (Current)

### Feature A: Smart Search Interface
- Topic search input and search execution.
- Results routed to dashboard and dedicated panels.

### Feature B: Resource Fetch (Firecrawl)
- Fetches top resources for topic.
- Stores title, URL, description.
- Has local fallback resources if Firecrawl unavailable.

### Feature C: AI Summary + Key Points + Related Topics
- Structured generation with learning-level adaptation:
  - Beginner: analogy + definitions
  - Intermediate: workflow + terminology
  - Advanced: tradeoffs + edge cases + deeper follow-up topics
- Provider behavior:
  - Gemini is primary (`llm_status: live`)
  - OpenRouter auto-fallback on transient Gemini failures (`llm_status: live-openrouter`)
  - local placeholders only if both live providers fail (`llm_status: fallback`)

### Feature D: Continue Learning Memory
- Persistent recent trail from local JSON.
- Personalized labels:
  - Recently explored
  - Revisited topic
  - Popular in your study trail

### Feature E: Study Plan Generator
- Generates 3 / 7 / 14 day plan.
- Saves plan in memory per topic snapshot.
- Restores plan from memory.

### Feature F: Topic Chat in AI Summary
- Follow-up Q&A on active topic.
- Context-aware via summary + key points + resources + plan.
- Persists chat history by topic.

### Feature G: Memory-First Search Optimization
- Before live API calls, checks memory snapshots.
- Match strategy:
  - exact match first
  - similar token overlap match second
- If cache hit:
  - returns memory result
  - avoids Firecrawl + Gemini live calls (API savings)

### Feature H: Freshness Metadata
- Memory-cached responses include freshness payload:
  - `last_searched_at`
  - `age_seconds`
  - human label (`just now`, `X min ago`, `X hr ago`, `X days ago`)
- Frontend shows cache freshness banner.

### Feature I: Memory Controls Panel
- Export memory JSON
- Clear all memory
- Per-topic actions:
  - Rename topic
  - Clear topic chat
  - Delete topic

### Feature J: FastMCP Integration
- Backend orchestration is implemented through MCP tools.
- API endpoints are MCP-client driven, improving modularity and provider swap flexibility.

### Feature K: Frontend LLM Provider Badge
- Tiny visible badge communicates active provider path:
  - `LLM: Gemini`
  - `LLM: OpenRouter (fallback)`
  - `LLM: Fallback`
- Badge appears in sidebar status and AI Summary panel.

---

## 7) API Endpoints (Current Contract)

## Health
- `GET /health`

## Search + History
- `POST /api/search`
  - input: `{ topic, learning_level, force_refresh }`
  - output: resources, summary, key points, related topics, memory info
  - may return cached payload (`source_status: memory-cache`)
- `GET /api/history`
  - output: recent searches + continue learning items

## Study Plan
- `POST /api/study-plan`
  - input: `{ topic, learning_level, duration_days }`
  - output: day-wise plan + memory refresh data

## Topic Chat
- `POST /api/chat`
  - input: `{ topic, question, learning_level, chat_history, context... }`
  - output: `reply`, updated `chat_history`, memory refresh data

## Memory Management
- `POST /api/memory/clear-chat`
  - input: `{ topic }`
- `POST /api/memory/rename-topic`
  - input: `{ old_topic, new_topic }`
- `POST /api/memory/delete-topic`
  - input: `{ topic }`
- `POST /api/memory/clear-all`
  - input: `{}`
- `GET /api/memory/export`
  - output: `{ memory_status, exported_at, history }`

---

## 8) End-to-End Functional Flow

### Search Flow
1. Student enters topic.
2. Backend checks memory cache unless `force_refresh=true`.
3. If cache hit:
   - serve from memory
   - include freshness metadata
4. If no cache hit:
   - Firecrawl retrieves resources
   - Gemini generates summary, key points, related topics
   - if Gemini fails transiently, OpenRouter automatically generates response
   - snapshot saved to memory

### Study Plan Flow
1. Student selects duration (3/7/14).
2. Backend generates plan from topic content.
3. Plan saved in topic snapshot.
4. Continue Learning can restore same plan later.

### Topic Chat Flow
1. Student asks follow-up question in AI Summary panel.
2. Backend builds context from snapshot + current panel data.
3. Gemini responds, or OpenRouter auto-fallback responds when Gemini is unavailable.
4. Updated chat history saved in snapshot.

### Memory Management Flow
1. User opens Continue Learning.
2. Per-topic actions or global controls modify JSON memory.
3. UI instantly refreshes with updated memory state.

---

## 9) Frontend UX Structure (Current)

Sidebar navigation:
- Dashboard
- Resources
- AI Summary
- Related Topics
- Study Plan
- Continue Learning

Dashboard:
- topic search bar
- suggestion chips
- learning level selector
- quick navigation cards

AI Summary panel:
- summary + key points
- LLM provider badge (`Gemini` / `OpenRouter fallback` / `Fallback`)
- topic chat thread + input

Continue Learning panel:
- memory controls panel
- per-topic restore/action cards

---

## 10) Important Implementation Decisions

### Why local JSON memory?
- Fast to implement and easy to demo.
- Persistent without adding database complexity.
- Good for MVP proof-of-value.

### Why memory-first search?
- Reduces API cost and latency.
- Improves UX for repeated or similar queries.
- Enables instant restore behavior.

### Why keep fallback modes?
- App remains demoable even if external APIs fail.
- Better reliability in classroom/exam/demo networks.

### Why MCP in MVP?
- Keeps backend orchestration clean and tool-based.
- Simplifies extension to new providers/tools without rewriting route logic.
- Improves testability (tool-level and route-level verification).

---

## 11) Known Limitations (Honest to Present)

- No authentication/authorization yet.
- Memory is file-based (single-instance scope), not multi-user DB-backed.
- Similarity matching is token-overlap, not advanced semantic search.
- No strict source citation per summary sentence.
- No production-grade monitoring or rate limiting yet.
- Memento is configured but not yet the active primary persistence adapter.

---

## 12) How to Run for Demo

## Backend
```powershell
cd C:\Users\aakhi\Desktop\GenAI\backend
.\.venv\Scripts\python.exe run.py
```

## Frontend
```powershell
cd C:\Users\aakhi\Desktop\GenAI\frontend
npm run dev
```

Frontend URL:
- `http://localhost:5173`

Backend URL:
- `http://localhost:5000`

---

## 13) Suggested Demo Script for Presentation

1. Search `Federated Learning`.
2. Show resources + summary + related topics.
3. Show LLM badge (`Gemini` or `OpenRouter fallback`) to explain reliability behavior.
4. Switch learning levels and re-run search to show depth changes.
5. Generate a 7-day study plan.
6. Ask 2 follow-up questions in Topic Chat.
7. Go to Continue Learning and restore snapshot.
8. Show memory controls:
   - Rename topic
   - Clear chat
   - Export JSON
   - Clear all memory
9. Search related phrase (like `Federated Learning Basics`) and show cached serve + freshness banner.

---

## 14) What to Say If Asked "What is the GenAI Value Here?"

- Generative AI is used in three core places:
  - adaptive summary generation
  - related topic recommendation
  - guided study-plan creation
  - interactive topic-level tutoring chat
- Plus memory intelligence:
  - persistent personalized learning trail
  - memory-first retrieval to optimize cost and speed

---

## 15) Next Logical Enhancements

- User login + per-user isolated memory (MongoDB as planned direction)
- Semantic memory matching with embeddings
- Source-grounded citations in summary/chat output
- Live refresh toggle in UI
- Shareable/exportable study plans (PDF/Doc)
- Topic difficulty estimation and adaptive planning

---

## 16) Final Summary (One-Line Pitch)

EduDiscover AI is a full-stack GenAI learning assistant that combines MCP-orchestrated retrieval, adaptive multi-provider AI teaching, study planning, and persistent memory management into one demo-ready student workspace.

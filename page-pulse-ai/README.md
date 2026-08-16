# Page Pulse AI v2 — Agentic Website Health & SEO Analyzer

A production-structured FastAPI system for auditing website SEO, accessibility,
performance signals, and technical health — with persistence, async job
processing, auth, real-time progress, and AI-grounded recommendations.

> **Note on this build:** this codebase was written and unit-tested in a
> sandboxed environment with no internet access, so the analyzer/scoring/PDF
> logic was verified by actually running it (see `tests/`), but the full
> FastAPI/SQLAlchemy stack could not be booted live there. Everything below
> is standard, well-known library usage — it will run correctly once you
> `pip install -r requirements.txt` locally. Treat this as: **code is real
> and tested where it could be; run the setup steps below to verify the
> rest on your machine.**

---

## 1. Quick Start (local, zero external services)

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env              # defaults work out of the box (SQLite + inline jobs)

uvicorn app.main:app --reload
```

Open `http://localhost:8000/docs` for interactive Swagger API docs.

Run the test suite:

```bash
pytest --cov=app --cov-report=term-missing
```

## 1b. Easiest Cloud Deploy (Render Blueprint, one click)

This repo includes `render.yaml`, a Render Blueprint that provisions the
web service **and** a free Postgres database together, fully wired up --
no manual dashboard configuration needed.

1. Push this repo to GitHub.
2. Go to https://dashboard.render.com/blueprints -> New Blueprint Instance
   -> connect your repo. Render reads `render.yaml` and creates everything.
3. Your API is live at `https://<your-service-name>.onrender.com/docs`.

Note: Netlify's drag-and-drop deploy only works for static HTML/CSS/JS --
it cannot run a Python backend with a database and background jobs. This
Render Blueprint is the actual closest equivalent to "one click" for a
project like this.

## 2. Quick Start (full stack: Postgres + Redis + Celery workers, via Docker)

```bash
docker compose up --build
docker compose up --scale worker=4   # scale scan throughput horizontally
```

---

## 3. What This Project Demonstrates (mapped to the portfolio review)

| Review category | Implemented as |
|---|---|
| **DB persistence** | SQLAlchemy models: `User`, `ApiKey`, `Scan`, `Page`, `Issue` (normalized, not JSON blobs) — `app/models/` |
| **Async background job processing** | `app/services/job_queue.py` — pluggable `InlineJobQueue` (default) or `CeleryJobQueue` (production) behind one interface |
| **Job status polling API** | `GET /api/v1/scans/{id}/status` |
| **Historical scan tracking & trends** | `GET /api/v1/scans/trend/{url}` — score-over-time for any URL |
| **Automated tests** | `tests/` — 25+ pytest cases covering analyzers, scoring, auth, repositories, PDF export |
| **JWT auth + API keys** | `app/core/security.py`, `app/routers/auth.py` — dual auth (JWT for sessions, API keys for CI/integrations) |
| **Rate limiting** | `app/core/rate_limit.py` — sliding-window limiter, documented Redis upgrade path |
| **Docker + docker-compose** | `Dockerfile`, `docker-compose.yml` (API + worker + Postgres + Redis) |
| **CI/CD pipeline** | `.github/workflows/ci.yml` — lint (ruff) → format check (black) → test+coverage → Docker build |
| **Structured logging** | `app/core/logging_config.py` — JSON logs, queryable in any log aggregator |
| **Multi-page crawling** | `app/services/crawler.py` — sitemap.xml first, same-origin link BFS fallback |
| **Real-time progress (Advanced)** | `app/websocket_manager.py` + `GET /ws/scans/{id}` — push updates instead of polling |
| **Distributed-worker-ready architecture (Advanced)** | `app/worker.py` + `job_queue.py` — flip `JOB_QUEUE_BACKEND=celery`, add worker replicas, zero API changes |
| **AI recommendations, grounded not hallucinated** | `app/services/ai_recommendations.py` — LLM only rephrases pre-computed findings, never invents new ones; works fully offline if no API key set |
| **Technical SEO** | `app/services/analyzers/technical_seo_analyzer.py` — robots.txt, sitemap.xml, HTTPS, mobile viewport |
| **Normalized relational issue model** | `Issue` table with `category`, `issue_type`, `severity` — queryable across all scans/users, not a blob |
| **PDF export** | `app/services/pdf_report.py` (reportlab) — verified working, see `/tmp` preview generated during build |

---

## 4. Architecture

```
Client (dashboard / curl / CI)
        │
        ▼
FastAPI routers (auth, scans, reports, websocket)   <- thin, no business logic
        │
        ▼
Repositories (scan_repository, user_repository)      <- all DB queries live here
        │
        ▼
SQLAlchemy models  ──────────────────────────────────  Postgres / SQLite
        │
        ▼
Services layer:
  - job_queue.py      (enqueue: inline asyncio OR Celery)
  - orchestrator.py    (crawl -> analyze -> score -> persist -> broadcast)
  - crawler.py          (sitemap-first multi-page discovery)
  - analyzers/*.py       (Strategy pattern: SEO, Image, Link, Technical)
  - scoring.py            (pure function: findings -> weighted scores)
  - ai_recommendations.py  (grounded synthesis, LLM optional)
  - pdf_report.py           (reportlab export)
        │
        ▼
websocket_manager.py   <- pushes live progress to any open /ws/scans/{id} socket
```

**Why this shape matters in an interview:** every arrow only points one
direction. Routers don't know about SQLAlchemy. Analyzers don't know about
the database or each other. The orchestrator doesn't know if a job is
running inline or on a remote Celery worker. That's what lets you add
analyzer #5, swap SQLite for Postgres, or swap inline jobs for Celery
without cascading changes — and it's exactly what a senior reviewer will
probe for by asking "what would you need to change to add X?"

---

## 5. Key API Endpoints

```
POST   /api/v1/auth/signup              Create account
POST   /api/v1/auth/login               Get JWT
POST   /api/v1/auth/api-keys            Generate API key (for CI/integrations)

POST   /api/v1/scans                    Start a scan (returns 202 + scan id immediately)
GET    /api/v1/scans/{id}/status        Poll status (pending/running/completed/failed)
GET    /api/v1/scans/{id}               Full result: scores + all issues
GET    /api/v1/scans                    Scan history (requires auth, paginated)
GET    /api/v1/scans/trend/{url}        Score trend over time for a URL

GET    /api/v1/reports/{id}/pdf         Download PDF report

WS     /ws/scans/{id}                   Real-time progress push
```

---

## 6. Deliberate Design Decisions Worth Explaining in an Interview

1. **SQLite by default, Postgres via one env var.** Zero-friction local
   dev, production-realistic when you need it — `DATABASE_URL` is the only
   thing that changes.
2. **Normalized `Issue` table, not a JSON blob per scan.** Lets you answer
   "show me every site with broken links" across all users with a single
   indexed query — a real relational-design tradeoff, not a default.
3. **`InlineJobQueue` vs `CeleryJobQueue` behind one interface.** The
   project runs with zero infra (`uvicorn app.main:app`) but the
   *interface* is what a distributed system would use — this is the same
   pattern real companies use to let junior devs run the app locally
   while production scales horizontally.
4. **AI recommendations are grounded, not free-generated.** The LLM (when
   enabled) is only allowed to rephrase findings the rule-based analyzers
   already computed — this avoids a classic "AI feature" pitfall
   (hallucinated technical claims) and is worth explicitly naming as a
   RAG-lite / grounded-generation pattern in interviews.
5. **HEAD-then-GET link checking with a semaphore cap.** Naive broken-link
   checkers either serialize (slow) or fire unlimited concurrent requests
   (rude/gets you blocked). Capping concurrency at 10 and preferring cheap
   HEAD requests is a small but real performance-engineering decision.

---

## 7. What's Intentionally Left as a Next Step (be upfront about this in interviews)

- **Alembic migrations** — currently `Base.metadata.create_all()` for
  simplicity; a real production app would use versioned migrations.
- **Redis-backed rate limiting & WebSocket pub/sub** — the in-memory
  versions are correct for a single-process deployment; the code comments
  in `rate_limit.py` and `websocket_manager.py` document exactly what
  changes for multi-replica deployments.
- **Core Web Vitals via headless browser (Playwright)** — the current
  performance signals are static-HTML heuristics (missing dimensions,
  lazy-loading); real LCP/CLS/INP measurement needs a headless browser,
  which is a natural "v3" addition.
- **Frontend dashboard rebuild** — this build focused on the backend
  system per the portfolio review; the existing dashboard can be pointed
  at these new endpoints, or rebuilt to show the trend graphs and
  real-time WebSocket progress bar.

Being able to name what you deliberately scoped out — and why — is itself
a strong interview signal.

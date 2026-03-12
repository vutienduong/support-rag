# Internal Support Copilot (Support RAG)

FastAPI app for internal support QA over support tickets, incident reports, runbooks, and wiki docs.

## PRD Coverage

- ETL -> embeddings -> vector DB -> RAG pipeline
- Data types: support tickets, incidents, runbooks, docs
- Features: question answering, citations, feedback loop
- Evaluation: groundedness, retrieval accuracy, hallucination rate
- Demo query: `backup failure Windows Server`

Architecture diagram: [docs/architecture.md](docs/architecture.md)

## Architecture Flow (Component Communication)

```mermaid
flowchart LR
    A["Input Documents\n(tickets/incidents/runbooks/wiki)"] --> B["IngestionService\nChunking + ETL"]
    B --> C["EmbeddingService\nOpenAI embeddings"]
    C --> D["VectorStore\nQdrant upsert"]

    U["User / Support Engineer"] -->|POST /query| API["FastAPI API Layer"]
    API --> R["RAGService Retriever"]
    R --> D
    R --> C
    R --> LLM["OpenAI LLM Synthesis"]
    LLM --> API
    API -->|answer + citations| U

    U -->|POST /feedback| API
    API --> F["FeedbackService"]
    F -->|low rating + corrected answer| B

    U -->|POST /evaluate| API
    API --> E["EvaluationService\nGroundedness/Retrieval/Hallucination"]
    E --> API
```

Communication summary:
- `IngestionService` chunks and transforms raw docs, then requests vectors from `EmbeddingService`.
- `VectorStore` persists vectors + metadata and serves top-k retrieval for `RAGService`.
- `RAGService` combines retriever context with LLM generation and returns citations.
- `FeedbackService` stores user feedback and can re-ingest corrections into the KB.
- `EvaluationService` scores answer quality from retrieved context and expected docs.

## Tech Stack

- Python + FastAPI
- Qdrant vector DB
- OpenAI embeddings + OpenAI LLM (with local fallback when API key missing)

## Project Structure

```
app/
  main.py
  config.py
  models.py
  data/sample_documents.json
  services/
    ingestion.py
    embedding.py
    vector_store.py
    rag.py
    feedback.py
    evaluation.py
docs/architecture.md
tests/
```

## Quick Start

1. Create and activate venv:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure environment:

```bash
cp .env.example .env
# set OPENAI_API_KEY for real embeddings + LLM answers
```

4. Run API:

```bash
uvicorn app.main:app --reload
```

## API Endpoints

- `GET /health`
- `GET /agent` (support agent web console)
- `GET /auth/me` (current user context + role)
- `GET /sync/status` (sync config/status, admin only)
- `POST /sync/run` (manual sync run, admin only)
- `POST /ingest` (custom documents)
- `POST /ingest/sample` (sample dataset)
- `POST /query` (RAG answer + citations)
- `POST /feedback` (store feedback and optionally re-ingest correction)
- `POST /evaluate` (groundedness/retrieval/hallucination)

## Agent UI

After starting the API, open:

`http://127.0.0.1:8000/agent`

The UI includes:

- Search panel for support questions with optional source filters.
- Answer panel with citations and retrieval score.
- One-click quality evaluation for groundedness/hallucination.
- Feedback form connected to the existing feedback loop.
- Token input + `Who Am I` check for auth-enabled mode.

## Auth and RBAC

Auth is token-based and can be enabled via environment variables.

- `AUTH_ENABLED=false` (default): all requests run as local admin for development.
- `AUTH_ENABLED=true`: request must include `Authorization: Bearer <token>`.
- `AUTH_TOKENS` is a JSON map from token to user profile, for example:

```json
{
  "admin-dev-token": { "username": "admin", "role": "admin" },
  "agent-dev-token": { "username": "agent", "role": "agent" },
  "viewer-dev-token": { "username": "viewer", "role": "viewer" }
}
```

Role permissions:

- `viewer`: `GET /agent`, `GET /auth/me`, `POST /query`, `POST /evaluate`
- `agent`: viewer permissions + `POST /feedback`
- `admin`: agent permissions + ingest and sync endpoints

## Background Sync ETL

This project now supports scheduled sync jobs.

- Source config file: `app/data/sync_sources.json`
- External feed files: `app/data/external_sources/*.json`
- Sync state file: `app/data/sync_state.json`
- Toggle scheduler:
  - `SYNC_ENABLED=true`
  - `SYNC_INTERVAL_SECONDS=900` (example: run every 15 minutes)

Manual sync run (admin):

```bash
curl -X POST http://127.0.0.1:8000/sync/run \\
  -H 'Authorization: Bearer admin-dev-token'
```

## Demo Flow

1. Ingest sample dataset:

```bash
curl -X POST http://127.0.0.1:8000/ingest/sample
```

2. Ask demo question:

```bash
curl -X POST http://127.0.0.1:8000/query \
  -H 'Content-Type: application/json' \
  -d '{
    "question": "Why backup job fails on Windows Server 2019?",
    "top_k": 5
  }'
```

3. Evaluate answer quality:

```bash
curl -X POST http://127.0.0.1:8000/evaluate \
  -H 'Content-Type: application/json' \
  -d '{
    "question": "Why backup job fails on Windows Server 2019?",
    "expected_doc_ids": ["incident-win2019-backup-vss", "runbook-win-backup-troubleshoot"],
    "top_k": 5
  }'
```

4. Submit corrective feedback:

```bash
curl -X POST http://127.0.0.1:8000/feedback \
  -H 'Content-Type: application/json' \
  -d '{
    "question": "Why backup job fails on Windows Server 2019?",
    "answer": "Previous answer...",
    "rating": 2,
    "corrected_answer": "Primary root cause is unhealthy VSS writers and shadow storage saturation after patching."
  }'
```

## Notes

- Without `OPENAI_API_KEY`, the app still works using deterministic local embeddings and retrieval-only fallback answer.
- Feedback with `rating <= 2` and `corrected_answer` is auto-ingested as `feedback_correction` knowledge.
- Auth and sync are both backward-compatible defaults (`AUTH_ENABLED=false`, `SYNC_ENABLED=false`).

## Deliverables Status

- GitHub repo: ready
- Architecture diagram: ready (`docs/architecture.md`)
- Demo video: not recorded in this repository

## Next Roadmap

1. [x] Build web UI for support agents (search panel, citation viewer, feedback form).
2. [x] Add auth + role-based access control for internal teams.
3. [x] Add background ETL jobs to sync from ticketing/wiki systems on schedule.
4. [ ] Add hybrid retrieval (BM25 + vector) and reranking for better precision.
5. [ ] Add automated evaluation dashboard with weekly trend reports.
6. [ ] Add production observability (latency, token usage, retrieval hit quality, error alerts).
7. [ ] Add prompt/version management and A/B testing for answer quality.

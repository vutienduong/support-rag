# Internal Support Copilot (Support RAG)

FastAPI app for internal support QA over support tickets, incident reports, runbooks, and wiki docs.

## PRD Coverage

- ETL -> embeddings -> vector DB -> RAG pipeline
- Data types: support tickets, incidents, runbooks, docs
- Features: question answering, citations, feedback loop
- Evaluation: groundedness, retrieval accuracy, hallucination rate
- Demo query: `backup failure Windows Server`

Architecture diagram: [docs/architecture.md](docs/architecture.md)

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
- `POST /ingest` (custom documents)
- `POST /ingest/sample` (sample dataset)
- `POST /query` (RAG answer + citations)
- `POST /feedback` (store feedback and optionally re-ingest correction)
- `POST /evaluate` (groundedness/retrieval/hallucination)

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

## Deliverables Status

- GitHub repo: ready
- Architecture diagram: ready (`docs/architecture.md`)
- Demo video: not recorded in this repository

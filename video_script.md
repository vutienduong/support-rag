# Video Script - Internal Support Copilot (10-15 minutes)

## Video Goal

Introduce the Internal Support Copilot app, explain architecture and component communication, then run a live end-to-end demo with evaluation and feedback loop.

## Target Duration

- Planned duration: 12 minutes
- Acceptable range: 10-15 minutes

## Pre-record Checklist

- Run API: `uvicorn app.main:app --reload`
- Keep terminal ready for `curl` commands
- Open these files for walkthrough:
  - `README.md`
  - `docs/architecture.md`
  - `app/main.py`
  - `app/services/rag.py`

---

## Timeline Script

### 0:00 - 0:45 | Opening

Narration:
"Hi everyone, today I will demo an Internal Support Copilot built with FastAPI, Qdrant, OpenAI embeddings, and a RAG pipeline. The goal is to help support engineers answer incident questions faster with citations and quality metrics."

On screen:
- Show project root and `README.md` title.

### 0:45 - 2:30 | Problem + PRD Scope

Narration:
"The app ingests four types of internal knowledge: support tickets, incident reports, runbooks, and wiki docs. Then we run ETL, chunking, embedding, vector indexing, retrieval, and LLM answer synthesis."

On screen:
- Scroll `README.md` PRD coverage section.
- Highlight features: QA, citations, feedback loop, evaluation metrics.

### 2:30 - 4:30 | Architecture + Component Communication

Narration:
"Here is the runtime flow. IngestionService chunks documents and sends text to EmbeddingService. VectorStore persists vectors in Qdrant. During query, RAGService retrieves top-k chunks, builds context, calls LLM, and returns answer with citations. FeedbackService stores user ratings and re-ingests corrections. EvaluationService reports groundedness, retrieval accuracy, and hallucination rate."

On screen:
- Show architecture mermaid in `README.md`.
- Optional: open `docs/architecture.md` quickly.

### 4:30 - 6:20 | Code Walkthrough (API Layer)

Narration:
"In `app/main.py`, we expose five main endpoints: sample ingestion, query, feedback, and evaluate. This keeps the app easy to integrate with existing internal tools."

On screen:
- Open `app/main.py`.
- Point to `POST /ingest/sample`, `POST /query`, `POST /feedback`, `POST /evaluate`.

### 6:20 - 8:10 | Live Demo: Ingest + Query

Narration:
"Now let's run a real scenario. I ingest sample incidents and ask: Why backup jobs fail on Windows Server 2019?"

On screen (terminal):

```bash
curl -X POST http://127.0.0.1:8000/ingest/sample
```

```bash
curl -X POST http://127.0.0.1:8000/query \
  -H 'Content-Type: application/json' \
  -d '{
    "question": "Why backup job fails on Windows Server 2019?",
    "top_k": 5
  }'
```

Narration follow-up:
"The response includes an answer and citations mapped to retrieved chunks. This helps support teams verify evidence instead of trusting a black-box answer."

### 8:10 - 9:40 | Live Demo: Evaluation Metrics

Narration:
"Next, we evaluate quality. Groundedness checks overlap with retrieved context. Retrieval accuracy checks whether expected documents were retrieved. Hallucination rate is one minus groundedness."

On screen:

```bash
curl -X POST http://127.0.0.1:8000/evaluate \
  -H 'Content-Type: application/json' \
  -d '{
    "question": "Why backup job fails on Windows Server 2019?",
    "expected_doc_ids": ["incident-win2019-backup-vss", "runbook-win-backup-troubleshoot"],
    "top_k": 5
  }'
```

### 9:40 - 11:10 | Live Demo: Feedback Loop

Narration:
"Now I submit low-rating feedback with a corrected answer. The app records this feedback and optionally re-ingests it as additional knowledge, so the system improves over time."

On screen:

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

Narration follow-up:
"This closes the loop between support operations and the knowledge base."

### 11:10 - 12:00 | Roadmap + Closing

Narration:
"Next steps are adding a support-agent UI, hybrid retrieval with reranking, role-based access control, and an evaluation dashboard. This gives a path from prototype to production-grade internal copilot."

On screen:
- Show `Next Roadmap` section in `README.md`.
- End on architecture diagram.

---

## Backup Talk Track (if you need +2 to +3 minutes)

- Explain local fallback mode when `OPENAI_API_KEY` is not set.
- Explain where sample data lives: `app/data/sample_documents.json`.
- Explain why citations are critical for trust in internal support workflows.

## Final CTA

"If you want, in the next iteration I can add a frontend dashboard and connect this to a real ticketing system for continuous ingestion."

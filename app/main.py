from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.models import (
    EvaluateRequest,
    EvaluateResponse,
    FeedbackRequest,
    FeedbackResponse,
    IngestRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
)
from app.services.embedding import EmbeddingService
from app.services.evaluation import EvaluationService
from app.services.feedback import FeedbackService
from app.services.ingestion import IngestionService
from app.services.rag import RAGService
from app.services.vector_store import VectorStore

settings = get_settings()
embedding_service = EmbeddingService(settings=settings)
vector_store = VectorStore(settings=settings)
ingestion_service = IngestionService(
    settings=settings,
    embedding_service=embedding_service,
    vector_store=vector_store,
)
rag_service = RAGService(
    settings=settings,
    embedding_service=embedding_service,
    vector_store=vector_store,
)
evaluation_service = EvaluationService()
feedback_service = FeedbackService(ingestion_service=ingestion_service)

app = FastAPI(title=settings.app_name)
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATE_DIR = BASE_DIR / "templates"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def root() -> dict[str, str]:
    return {"app": settings.app_name, "status": "ready"}


@app.get("/agent")
def agent_console() -> FileResponse:
    return FileResponse(TEMPLATE_DIR / "agent.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ingest", response_model=IngestResponse)
def ingest_documents(request: IngestRequest) -> IngestResponse:
    try:
        ingested_documents, ingested_chunks = ingestion_service.ingest_documents(request.documents)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc

    return IngestResponse(ingested_documents=ingested_documents, ingested_chunks=ingested_chunks)


@app.post("/ingest/sample", response_model=IngestResponse)
def ingest_sample() -> IngestResponse:
    try:
        ingested_documents, ingested_chunks = ingestion_service.ingest_sample_dataset()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Sample dataset not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Sample ingestion failed: {exc}") from exc

    return IngestResponse(ingested_documents=ingested_documents, ingested_chunks=ingested_chunks)


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    try:
        answer, citations, _ = rag_service.answer_question(
            question=request.question,
            top_k=request.top_k,
            doc_types=request.doc_types,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Query failed: {exc}") from exc

    return QueryResponse(answer=answer, citations=citations, retrieved_count=len(citations))


@app.post("/feedback", response_model=FeedbackResponse)
def feedback(request: FeedbackRequest) -> FeedbackResponse:
    try:
        feedback_id, ingested = feedback_service.record_feedback(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Feedback processing failed: {exc}") from exc

    return FeedbackResponse(feedback_id=feedback_id, stored=True, ingested_as_knowledge=ingested)


@app.post("/evaluate", response_model=EvaluateResponse)
def evaluate(request: EvaluateRequest) -> EvaluateResponse:
    try:
        generated_answer, citations, context = rag_service.answer_question(
            question=request.question,
            top_k=request.top_k,
        )
        answer = request.answer or generated_answer
        groundedness, retrieval_accuracy, hallucination_rate = evaluation_service.evaluate(
            answer=answer,
            context=context,
            citations=citations,
            expected_doc_ids=request.expected_doc_ids,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {exc}") from exc

    return EvaluateResponse(
        answer=answer,
        groundedness=groundedness,
        retrieval_accuracy=retrieval_accuracy,
        hallucination_rate=hallucination_rate,
        citations=citations,
    )

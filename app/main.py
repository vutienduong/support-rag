import asyncio
import logging
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Header
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.models import (
    AuthMeResponse,
    EvaluateRequest,
    EvaluateResponse,
    FeedbackRequest,
    FeedbackResponse,
    IngestRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
    SyncRunResponse,
    SyncStatusResponse,
    UserContext,
)
from app.services.auth import AuthService
from app.services.embedding import EmbeddingService
from app.services.evaluation import EvaluationService
from app.services.feedback import FeedbackService
from app.services.ingestion import IngestionService
from app.services.rag import RAGService
from app.services.sync import SyncService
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
auth_service = AuthService(settings=settings)
sync_service = SyncService(settings=settings, ingestion_service=ingestion_service)

app = FastAPI(title=settings.app_name)
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATE_DIR = BASE_DIR / "templates"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
logger = logging.getLogger(__name__)
sync_loop_task: asyncio.Task | None = None


def get_current_user(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> UserContext:
    return auth_service.authenticate(authorization_header=authorization)


def role_guard(allowed_roles: set[str]):
    def _guard(user: UserContext = Depends(get_current_user)) -> UserContext:
        return auth_service.ensure_role(user=user, allowed_roles=allowed_roles)

    return _guard


viewer_or_above = role_guard({"viewer", "agent", "admin"})
agent_or_above = role_guard({"agent", "admin"})
admin_only = role_guard({"admin"})


async def periodic_sync_loop() -> None:
    interval = max(settings.sync_interval_seconds, 30)
    while True:
        try:
            result = sync_service.run_sync_once()
            logger.info(
                "Background sync complete: sources=%s seen=%s ingested=%s chunks=%s",
                result.sources_processed,
                result.documents_seen,
                result.documents_ingested,
                result.chunks_ingested,
            )
        except Exception as exc:
            logger.exception("Background sync failed: %s", exc)

        await asyncio.sleep(interval)


@app.on_event("startup")
async def startup_event() -> None:
    global sync_loop_task
    auth_service.reload()
    if settings.sync_enabled:
        sync_loop_task = asyncio.create_task(periodic_sync_loop())


@app.on_event("shutdown")
async def shutdown_event() -> None:
    global sync_loop_task
    if sync_loop_task:
        sync_loop_task.cancel()
        try:
            await sync_loop_task
        except asyncio.CancelledError:
            pass
        sync_loop_task = None


@app.get("/")
def root() -> dict[str, str]:
    return {"app": settings.app_name, "status": "ready"}


@app.get("/agent")
def agent_console(_: UserContext = Depends(viewer_or_above)) -> FileResponse:
    return FileResponse(TEMPLATE_DIR / "agent.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/auth/me", response_model=AuthMeResponse)
def auth_me(user: UserContext = Depends(viewer_or_above)) -> AuthMeResponse:
    return AuthMeResponse(username=user.username, role=user.role, auth_enabled=user.auth_enabled)


@app.post("/ingest", response_model=IngestResponse)
def ingest_documents(request: IngestRequest, _: UserContext = Depends(admin_only)) -> IngestResponse:
    try:
        ingested_documents, ingested_chunks = ingestion_service.ingest_documents(request.documents)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {exc}") from exc

    return IngestResponse(ingested_documents=ingested_documents, ingested_chunks=ingested_chunks)


@app.post("/ingest/sample", response_model=IngestResponse)
def ingest_sample(_: UserContext = Depends(admin_only)) -> IngestResponse:
    try:
        ingested_documents, ingested_chunks = ingestion_service.ingest_sample_dataset()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Sample dataset not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Sample ingestion failed: {exc}") from exc

    return IngestResponse(ingested_documents=ingested_documents, ingested_chunks=ingested_chunks)


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest, _: UserContext = Depends(viewer_or_above)) -> QueryResponse:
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
def feedback(request: FeedbackRequest, _: UserContext = Depends(agent_or_above)) -> FeedbackResponse:
    try:
        feedback_id, ingested = feedback_service.record_feedback(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Feedback processing failed: {exc}") from exc

    return FeedbackResponse(feedback_id=feedback_id, stored=True, ingested_as_knowledge=ingested)


@app.post("/evaluate", response_model=EvaluateResponse)
def evaluate(request: EvaluateRequest, _: UserContext = Depends(viewer_or_above)) -> EvaluateResponse:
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


@app.get("/sync/status", response_model=SyncStatusResponse)
def sync_status(_: UserContext = Depends(admin_only)) -> SyncStatusResponse:
    return sync_service.status()


@app.post("/sync/run", response_model=SyncRunResponse)
def sync_run(_: UserContext = Depends(admin_only)) -> SyncRunResponse:
    try:
        return sync_service.run_sync_once()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Sync failed: {exc}") from exc

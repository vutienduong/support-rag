from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


SourceType = Literal["support_ticket", "incident_report", "runbook", "wiki_doc", "feedback_correction"]
RoleType = Literal["viewer", "agent", "admin"]


class DocumentInput(BaseModel):
    title: str
    content: str
    source_type: SourceType
    tags: list[str] = Field(default_factory=list)
    external_id: str | None = None


class IngestRequest(BaseModel):
    documents: list[DocumentInput]


class IngestResponse(BaseModel):
    ingested_documents: int
    ingested_chunks: int


class Citation(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    source_type: SourceType
    score: float
    excerpt: str


class QueryRequest(BaseModel):
    question: str
    top_k: int = Field(default=5, ge=1, le=20)
    doc_types: list[SourceType] | None = None


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    retrieved_count: int


class FeedbackRequest(BaseModel):
    question: str
    answer: str
    rating: int = Field(ge=1, le=5)
    comment: str | None = None
    corrected_answer: str | None = None


class FeedbackResponse(BaseModel):
    feedback_id: str
    stored: bool
    ingested_as_knowledge: bool


class EvaluateRequest(BaseModel):
    question: str
    answer: str | None = None
    expected_doc_ids: list[str] | None = None
    top_k: int = Field(default=5, ge=1, le=20)


class EvaluateResponse(BaseModel):
    answer: str
    groundedness: float
    retrieval_accuracy: float | None
    hallucination_rate: float
    citations: list[Citation]


class FeedbackEntry(BaseModel):
    feedback_id: str
    created_at: datetime
    question: str
    answer: str
    rating: int
    comment: str | None
    corrected_answer: str | None


class UserContext(BaseModel):
    username: str
    role: RoleType
    auth_enabled: bool


class AuthMeResponse(BaseModel):
    username: str
    role: RoleType
    auth_enabled: bool


class SyncRunResponse(BaseModel):
    sources_processed: int
    documents_seen: int
    documents_ingested: int
    chunks_ingested: int
    run_at: datetime


class SyncStatusResponse(BaseModel):
    enabled: bool
    interval_seconds: int
    state_file: str

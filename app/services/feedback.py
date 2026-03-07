import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

from app.models import DocumentInput, FeedbackEntry, FeedbackRequest
from app.services.ingestion import IngestionService


class FeedbackService:
    def __init__(self, ingestion_service: IngestionService):
        self.ingestion_service = ingestion_service
        self.feedback_path = Path(__file__).resolve().parent.parent / "data" / "feedback.jsonl"

    def record_feedback(self, payload: FeedbackRequest) -> tuple[str, bool]:
        feedback_id = str(uuid.uuid4())
        entry = FeedbackEntry(
            feedback_id=feedback_id,
            created_at=datetime.now(UTC),
            question=payload.question,
            answer=payload.answer,
            rating=payload.rating,
            comment=payload.comment,
            corrected_answer=payload.corrected_answer,
        )

        self.feedback_path.parent.mkdir(parents=True, exist_ok=True)
        with self.feedback_path.open("a", encoding="utf-8") as file:
            file.write(entry.model_dump_json())
            file.write("\n")

        ingested = False
        if payload.corrected_answer and payload.rating <= 2:
            correction_doc = DocumentInput(
                title=f"Feedback correction for question: {payload.question[:80]}",
                content=(
                    f"Question: {payload.question}\n"
                    f"Incorrect answer: {payload.answer}\n"
                    f"Corrected answer: {payload.corrected_answer}\n"
                ),
                source_type="feedback_correction",
                tags=["feedback", "correction"],
                external_id=f"feedback-{feedback_id}",
            )
            self.ingestion_service.ingest_documents([correction_doc])
            ingested = True

        return feedback_id, ingested

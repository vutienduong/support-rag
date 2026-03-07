import json
import uuid
from pathlib import Path

from app.config import Settings
from app.models import DocumentInput
from app.services.embedding import EmbeddingService
from app.services.vector_store import VectorStore


class IngestionService:
    def __init__(self, settings: Settings, embedding_service: EmbeddingService, vector_store: VectorStore):
        self.settings = settings
        self.embedding_service = embedding_service
        self.vector_store = vector_store

    def ingest_documents(self, documents: list[DocumentInput]) -> tuple[int, int]:
        all_chunks: list[dict] = []
        for document in documents:
            doc_id = document.external_id or str(uuid.uuid4())
            chunks = self._chunk_document(
                doc_id=doc_id,
                title=document.title,
                source_type=document.source_type,
                content=document.content,
                tags=document.tags,
            )
            all_chunks.extend(chunks)

        if not all_chunks:
            return len(documents), 0

        vectors = self.embedding_service.embed_texts([chunk["content"] for chunk in all_chunks])
        ingested_chunks = self.vector_store.upsert_chunks(chunks=all_chunks, vectors=vectors)
        return len(documents), ingested_chunks

    def ingest_sample_dataset(self) -> tuple[int, int]:
        sample_path = Path(__file__).resolve().parent.parent / "data" / "sample_documents.json"
        with sample_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        docs = [DocumentInput(**item) for item in payload["documents"]]
        return self.ingest_documents(docs)

    def _chunk_document(
        self,
        doc_id: str,
        title: str,
        source_type: str,
        content: str,
        tags: list[str],
    ) -> list[dict]:
        chunk_size = self.settings.chunk_size
        overlap = min(self.settings.chunk_overlap, max(chunk_size // 2, 0))

        chunks = []
        start = 0
        index = 0
        content_length = len(content)
        while start < content_length:
            end = min(start + chunk_size, content_length)
            chunk_text = content[start:end].strip()
            if chunk_text:
                chunks.append(
                    {
                        "chunk_id": f"{doc_id}::chunk::{index}",
                        "doc_id": doc_id,
                        "title": title,
                        "source_type": source_type,
                        "content": chunk_text,
                        "chunk_index": index,
                        "tags": tags,
                    }
                )
                index += 1

            if end == content_length:
                break

            start = max(end - overlap, start + 1)

        return chunks

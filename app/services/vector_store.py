import uuid
import logging

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, FieldCondition, Filter, MatchValue, PointStruct, VectorParams

from app.config import Settings

logger = logging.getLogger(__name__)


class VectorStore:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.collection_name = settings.qdrant_collection
        if settings.qdrant_url:
            self.client = QdrantClient(url=settings.qdrant_url)
        else:
            try:
                self.client = QdrantClient(path=settings.qdrant_path)
            except RuntimeError as exc:
                # Local embedded Qdrant locks the folder for single-process access.
                logger.warning("Qdrant path is locked, falling back to in-memory mode: %s", exc)
                self.client = QdrantClient(path=":memory:")

    def ensure_collection(self, vector_size: int) -> None:
        collections = self.client.get_collections().collections
        if any(collection.name == self.collection_name for collection in collections):
            return

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )

    def upsert_chunks(self, chunks: list[dict], vectors: list[list[float]]) -> int:
        if not chunks:
            return 0

        self.ensure_collection(vector_size=len(vectors[0]))

        points = []
        for chunk, vector in zip(chunks, vectors, strict=True):
            chunk_id = chunk.get("chunk_id") or str(uuid.uuid4())
            point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id))
            payload = {
                "chunk_id": chunk_id,
                "doc_id": chunk["doc_id"],
                "title": chunk["title"],
                "source_type": chunk["source_type"],
                "content": chunk["content"],
                "chunk_index": chunk["chunk_index"],
                "tags": chunk.get("tags", []),
            }
            points.append(PointStruct(id=point_id, vector=vector, payload=payload))

        self.client.upsert(collection_name=self.collection_name, points=points)
        return len(points)

    def search(
        self,
        query_vector: list[float],
        limit: int,
        doc_types: list[str] | None = None,
    ):
        query_filter = None
        if doc_types:
            query_filter = Filter(
                should=[
                    FieldCondition(key="source_type", match=MatchValue(value=doc_type))
                    for doc_type in doc_types
                ]
            )

        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=limit,
            query_filter=query_filter,
            with_payload=True,
        )
        return response.points

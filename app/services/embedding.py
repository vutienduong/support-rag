import hashlib
import math
import re

from openai import OpenAI

from app.config import Settings


class EmbeddingService:
    def __init__(self, settings: Settings, dimension: int = 512):
        self.settings = settings
        self.dimension = dimension
        self._client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        if self._client:
            response = self._client.embeddings.create(
                model=self.settings.embedding_model,
                input=texts,
            )
            return [item.embedding for item in response.data]

        return [self._local_embedding(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]

    def _local_embedding(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        for token in re.findall(r"[a-zA-Z0-9_]+", text.lower()):
            digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
            slot = int(digest[:8], 16) % self.dimension
            vector[slot] += 1.0

        norm = math.sqrt(sum(x * x for x in vector))
        if norm == 0:
            return vector

        return [x / norm for x in vector]

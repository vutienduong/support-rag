from openai import OpenAI

from app.config import Settings
from app.models import Citation
from app.services.embedding import EmbeddingService
from app.services.vector_store import VectorStore


class RAGService:
    def __init__(self, settings: Settings, embedding_service: EmbeddingService, vector_store: VectorStore):
        self.settings = settings
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        self._client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    def answer_question(
        self,
        question: str,
        top_k: int,
        doc_types: list[str] | None = None,
    ) -> tuple[str, list[Citation], str]:
        query_vector = self.embedding_service.embed_query(question)
        hits = self.vector_store.search(query_vector=query_vector, limit=top_k, doc_types=doc_types)

        citations: list[Citation] = []
        context_blocks: list[str] = []
        for rank, hit in enumerate(hits, start=1):
            payload = hit.payload or {}
            excerpt = (payload.get("content") or "")[:350]
            citation = Citation(
                chunk_id=str(payload.get("chunk_id") or hit.id),
                doc_id=str(payload.get("doc_id") or "unknown"),
                title=str(payload.get("title") or "Untitled"),
                source_type=payload.get("source_type") or "wiki_doc",
                score=float(hit.score or 0.0),
                excerpt=excerpt,
            )
            citations.append(citation)
            context_blocks.append(
                f"[{rank}] {citation.title} ({citation.source_type})\n"
                f"doc_id={citation.doc_id}, chunk_id={citation.chunk_id}\n"
                f"{payload.get('content', '')}"
            )

        context = "\n\n".join(context_blocks)
        answer = self._generate_answer(question=question, context=context)
        return answer, citations, context

    def _generate_answer(self, question: str, context: str) -> str:
        if not context:
            return "I could not find relevant internal documents for this question."

        if self._client:
            system_prompt = (
                "You are an internal support copilot. "
                "Answer only with evidence from provided context. "
                "If evidence is missing, say what is unknown. "
                "Always keep the answer concise and operational."
            )
            user_prompt = (
                "Question:\n"
                f"{question}\n\n"
                "Context:\n"
                f"{context}\n\n"
                "Return answer and refer to sources as [1], [2], etc."
            )
            completion = self._client.chat.completions.create(
                model=self.settings.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
            )
            return completion.choices[0].message.content or "No answer generated."

        first_line = context.splitlines()[0] if context else ""
        return (
            "OpenAI API key is not configured, so this is a retrieval-only fallback answer. "
            f"Top evidence: {first_line}."
        )

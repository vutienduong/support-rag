import re

from app.models import Citation

_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "if",
    "in",
    "into",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "to",
    "with",
}


class EvaluationService:
    def compute_groundedness(self, answer: str, context: str) -> float:
        answer_tokens = self._normalize(answer)
        context_tokens = set(self._normalize(context))

        if not answer_tokens:
            return 0.0

        overlap = sum(1 for token in answer_tokens if token in context_tokens)
        score = overlap / len(answer_tokens)
        return round(min(max(score, 0.0), 1.0), 4)

    def compute_retrieval_accuracy(
        self,
        citations: list[Citation],
        expected_doc_ids: list[str] | None,
    ) -> float | None:
        if not expected_doc_ids:
            return None

        expected = set(expected_doc_ids)
        retrieved = {citation.doc_id for citation in citations}

        if not expected:
            return None

        hits = len(expected.intersection(retrieved))
        return round(hits / len(expected), 4)

    def evaluate(
        self,
        answer: str,
        context: str,
        citations: list[Citation],
        expected_doc_ids: list[str] | None,
    ) -> tuple[float, float | None, float]:
        groundedness = self.compute_groundedness(answer=answer, context=context)
        retrieval_accuracy = self.compute_retrieval_accuracy(citations=citations, expected_doc_ids=expected_doc_ids)
        hallucination_rate = round(1.0 - groundedness, 4)
        return groundedness, retrieval_accuracy, hallucination_rate

    def _normalize(self, text: str) -> list[str]:
        tokens = re.findall(r"[a-zA-Z0-9_]+", text.lower())
        return [token for token in tokens if token not in _STOPWORDS and len(token) > 1]

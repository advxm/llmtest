"""Small, transparent TF-IDF retriever for classroom-sized documents."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
import re
from typing import Iterable

from .documents import DocumentChunk


_TOKEN_RE = re.compile(r"\b\w{2,}\b", flags=re.UNICODE)

_STOPWORDS = {
    "a", "ai", "au", "aux", "avec", "ce", "ces", "cette", "dans", "de", "des", "du",
    "elle", "en", "est", "et", "il", "la", "le", "les", "leur", "mais", "ne", "nous",
    "ou", "par", "pas", "pour", "que", "qui", "se", "son", "sur", "un", "une", "vous",
    "and", "are", "for", "from", "how", "in", "is", "of", "on", "or", "that", "the",
    "this", "to", "what", "with",
}


def tokenize(text: str) -> list[str]:
    return [token for token in _TOKEN_RE.findall(text.casefold()) if token not in _STOPWORDS]


def _normalise(vector: dict[str, float]) -> tuple[dict[str, float], float]:
    norm = math.sqrt(sum(weight * weight for weight in vector.values()))
    return vector, norm


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    source_id: str
    chunk: DocumentChunk
    score: float


class TfidfRetriever:
    """Rank document chunks using a local TF-IDF cosine similarity."""

    def __init__(self, chunks: Iterable[DocumentChunk]):
        self.chunks = tuple(chunks)
        if not self.chunks:
            raise ValueError("Le moteur de recherche nécessite au moins un passage.")

        token_counts = [Counter(tokenize(chunk.text)) for chunk in self.chunks]
        document_frequency: Counter[str] = Counter()
        for counts in token_counts:
            document_frequency.update(counts.keys())

        size = len(self.chunks)
        self.idf = {
            token: math.log((1 + size) / (1 + frequency)) + 1
            for token, frequency in document_frequency.items()
        }
        self._vectors: list[dict[str, float]] = []
        self._norms: list[float] = []
        for counts in token_counts:
            vector = self._weighted_vector(counts)
            vector, norm = _normalise(vector)
            self._vectors.append(vector)
            self._norms.append(norm)

    def _weighted_vector(self, counts: Counter[str]) -> dict[str, float]:
        total = sum(counts.values()) or 1
        return {
            token: (count / total) * self.idf[token]
            for token, count in counts.items()
            if token in self.idf
        }

    def search(
        self,
        query: str,
        *,
        top_k: int = 3,
        min_score: float = 0.035,
    ) -> list[RetrievedChunk]:
        if top_k < 1:
            raise ValueError("top_k doit être supérieur ou égal à 1.")
        query_vector = self._weighted_vector(Counter(tokenize(query)))
        query_vector, query_norm = _normalise(query_vector)
        if not query_vector or query_norm == 0:
            return []

        ranked: list[tuple[float, int]] = []
        for index, (document_vector, document_norm) in enumerate(zip(self._vectors, self._norms)):
            if document_norm == 0:
                continue
            dot_product = sum(
                weight * document_vector.get(token, 0.0)
                for token, weight in query_vector.items()
            )
            score = dot_product / (query_norm * document_norm)
            if score >= min_score:
                ranked.append((score, index))

        ranked.sort(key=lambda item: (-item[0], item[1]))
        return [
            RetrievedChunk(source_id=f"S{rank + 1}", chunk=self.chunks[index], score=score)
            for rank, (score, index) in enumerate(ranked[:top_k])
        ]

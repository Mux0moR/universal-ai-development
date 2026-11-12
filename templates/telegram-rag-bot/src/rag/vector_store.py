"""Vector storage and cosine similarity retrieval engine."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    """Compute cosine similarity between two float vectors."""
    if len(v1) != len(v2) or not v1:
        return 0.0
    dot_product = sum(a * b for a, b in zip(v1, v2))
    norm_a = math.sqrt(sum(a * a for a, b in zip(v1, v2)))
    norm_b = math.sqrt(sum(b * b for a, b in zip(v1, v2)))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot_product / (norm_a * norm_b)


@dataclass
class VectorRecord:
    chunk_id: str
    source: str
    title: str
    content: str
    embedding: list[float]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> VectorRecord:
        return cls(
            chunk_id=data["chunk_id"],
            source=data["source"],
            title=data["title"],
            content=data["content"],
            embedding=data["embedding"],
        )


class VectorStore:
    """Local vector store for semantic retrieval."""

    def __init__(self, persistence_file: Path | None = None) -> None:
        self.persistence_file = persistence_file
        self.records: list[VectorRecord] = []
        if self.persistence_file and self.persistence_file.is_file():
            self.load()

    def add_record(self, record: VectorRecord) -> None:
        self.records.append(record)

    def clear(self) -> None:
        self.records.clear()

    def search(
        self,
        query_vector: list[float],
        top_k: int = 3,
        min_threshold: float = 0.0,
    ) -> list[tuple[VectorRecord, float]]:
        """Search records and return top_k tuples of (record, similarity_score) >= min_threshold."""
        scored: list[tuple[VectorRecord, float]] = []
        for record in self.records:
            score = cosine_similarity(query_vector, record.embedding)
            if score >= min_threshold:
                scored.append((record, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def save(self) -> None:
        if not self.persistence_file:
            return
        self.persistence_file.parent.mkdir(parents=True, exist_ok=True)
        data = [r.to_dict() for r in self.records]
        with self.persistence_file.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load(self) -> None:
        if (
            not self.persistence_file
            or not self.persistence_file.is_file()
            or self.persistence_file.stat().st_size == 0
        ):
            return
        with self.persistence_file.open("r", encoding="utf-8") as f:
            data = json.load(f)
        self.records = [VectorRecord.from_dict(item) for item in data]

"""Unit tests for Wiki RAG parsing and vector similarity."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from src.rag.markdown_parser import parse_markdown_file
from src.rag.vector_store import VectorRecord, VectorStore, cosine_similarity


def test_cosine_similarity() -> None:
    v1 = [1.0, 0.0, 0.0]
    v2 = [1.0, 0.0, 0.0]
    assert pytest.approx(cosine_similarity(v1, v2)) == 1.0

    v_orthogonal = [0.0, 1.0, 0.0]
    assert pytest.approx(cosine_similarity(v_1 := v1, v_orthogonal)) == 0.0


def test_markdown_parser() -> None:
    sample_content = """# Main Header
Introductory text here.

## Feature One
Details of feature one.

## Feature Two
Details of feature two.
"""
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(sample_content)
        temp_path = Path(f.name)

    try:
        chunks = parse_markdown_file(temp_path)
        assert len(chunks) == 3
        assert chunks[0].title == "Main Header"
        assert "Introductory text" in chunks[0].content
        assert chunks[1].title == "Feature One"
        assert chunks[2].title == "Feature Two"
    finally:
        temp_path.unlink()


def test_vector_store_search_and_persistence() -> None:
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        storage_file = Path(f.name)

    try:
        store = VectorStore(persistence_file=storage_file)
        store.add_record(
            VectorRecord(
                chunk_id="c1",
                source="doc1.md",
                title="Doc 1",
                content="Text 1",
                embedding=[1.0, 0.0, 0.0],
            )
        )
        store.add_record(
            VectorRecord(
                chunk_id="c2",
                source="doc2.md",
                title="Doc 2",
                content="Text 2",
                embedding=[0.0, 1.0, 0.0],
            )
        )
        store.save()

        # Reload in fresh store
        loaded_store = VectorStore(persistence_file=storage_file)
        results = loaded_store.search(query_vector=[0.9, 0.1, 0.0], top_k=1)
        assert len(results) == 1
        assert results[0][0].chunk_id == "c1"

        # Test min_threshold filtering
        filtered_results = loaded_store.search(
            query_vector=[0.0, 0.0, 1.0],  # Orthogonal to both
            top_k=5,
            min_threshold=0.5,
        )
        assert len(filtered_results) == 0
    finally:
        storage_file.unlink()

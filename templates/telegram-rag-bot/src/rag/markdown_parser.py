"""Markdown parser and semantic section chunker for Wiki-first RAG."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class DocumentChunk:
    """Represents a discrete semantic chunk extracted from a Markdown document."""

    source: str
    title: str
    content: str
    chunk_id: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


HEADER_PATTERN = re.compile(r"^(#{1,4})\s+(.+)$", re.MULTILINE)


def parse_markdown_file(path: Path) -> list[DocumentChunk]:
    """Parse a single Markdown file and split it into header-based chunks."""
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    chunks: list[DocumentChunk] = []
    current_title = path.stem.replace("_", " ").title()
    current_lines: list[str] = []
    chunk_index = 0

    for line in lines:
        match = HEADER_PATTERN.match(line)
        if match:
            # If we already accumulated lines, save previous chunk
            content = "\n".join(current_lines).strip()
            if content:
                chunks.append(
                    DocumentChunk(
                        source=path.name,
                        title=current_title,
                        content=content,
                        chunk_id=f"{path.stem}_{chunk_index}",
                    )
                )
                chunk_index += 1
                current_lines = []
            current_title = match.group(2).strip()
        else:
            current_lines.append(line)

    # Save remaining content
    content = "\n".join(current_lines).strip()
    if content:
        chunks.append(
            DocumentChunk(
                source=path.name,
                title=current_title,
                content=content,
                chunk_id=f"{path.stem}_{chunk_index}",
            )
        )

    return chunks


def load_markdown_directory(directory: Path) -> list[DocumentChunk]:
    """Load and parse all Markdown files in the specified directory."""
    if not directory.is_dir():
        return []

    all_chunks: list[DocumentChunk] = []
    for md_file in sorted(directory.rglob("*.md")):
        if md_file.is_file():
            all_chunks.extend(parse_markdown_file(md_file))
    return all_chunks

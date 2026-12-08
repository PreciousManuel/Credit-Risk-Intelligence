"""Lightweight local retrieval over Credit Risk Intelligence project files."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

SUPPORTED = {".md", ".py", ".ipynb", ".pdf"}
EXCLUDED_PARTS = {".git", ".venv", "venv", "__pycache__", ".streamlit"}


def _notebook_text(path: Path) -> str:
    data = json.loads(path.read_text(encoding="utf-8"))
    parts = []
    for cell in data.get("cells", []):
        source = "".join(cell.get("source", []))
        if source.strip():
            parts.append(f"[{cell.get('cell_type', 'cell').upper()} CELL]\n{source}")
    return "\n\n".join(parts)


def _pdf_text(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("PDF support requires pypdf. Add pypdf to requirements.txt.") from exc
    reader = PdfReader(str(path))
    return "\n\n".join(page.extract_text() or "" for page in reader.pages)


def _read_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".ipynb":
        return _notebook_text(path)
    if suffix == ".pdf":
        return _pdf_text(path)
    return path.read_text(encoding="utf-8", errors="ignore")


def _split_text(text: str, chunk_size: int = 1200, overlap: int = 180) -> list[str]:
    text = text.replace("\r\n", "\n").strip()
    if not text:
        return []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = text.rfind("\n", start + chunk_size // 2, end)
            if boundary > start:
                end = boundary
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


class ProjectKnowledgeBase:
    """TF-IDF retrieval; requires no hosted vector database or embedding API."""

    def __init__(self, root: Path):
        self.root = root
        self.records: list[dict[str, str]] = []
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in SUPPORTED:
                continue
            relative = path.relative_to(root)
            if any(part in EXCLUDED_PARTS for part in relative.parts):
                continue
            # Avoid indexing generated output, secrets, or unrelated large data files.
            try:
                content = _read_file(path)
            except Exception as exc:
                self.records.append({"source": str(relative), "text": f"Document could not be indexed: {exc}"})
                continue
            for chunk in _split_text(content):
                self.records.append({"source": str(relative), "text": chunk})

        if not self.records:
            self.vectorizer = None
            self.matrix = None
            return
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            max_features=30000,
            sublinear_tf=True,
        )
        self.matrix = self.vectorizer.fit_transform([r["text"] for r in self.records])

    def search(self, query: str, top_k: int = 5) -> list[dict[str, str | float]]:
        if not query.strip() or self.matrix is None:
            return []
        query_vector = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vector, self.matrix).ravel()
        best = scores.argsort()[::-1][:top_k]
        results = []
        for index in best:
            score = float(scores[index])
            if score < 0.035:
                continue
            record = self.records[int(index)]
            results.append({"source": record["source"], "text": record["text"], "score": score})
        return results

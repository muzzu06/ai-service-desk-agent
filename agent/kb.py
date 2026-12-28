"""Markdown knowledge-base retrieval with a small TF-IDF implementation.

No embeddings service, no third-party packages: articles are tokenised,
inverse document frequencies are computed over the local ``kb/`` folder,
and tickets are ranked against articles by cosine similarity. Title terms
are weighted higher because article titles are curated.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .models import KBHit

STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "in", "on", "for", "is",
    "are", "was", "were", "i", "my", "me", "we", "you", "it", "this",
    "that", "with", "not", "no", "can", "cannot", "when", "after",
    "before", "from", "at", "by", "be", "am", "have", "has", "had",
    "please", "help", "issue", "problem", "user", "users",
}
_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9\-]*")


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]


@dataclass
class Article:
    title: str
    path: Path
    body: str
    checklist: list[str]
    term_freq: Counter


class KnowledgeBase:
    def __init__(self, kb_dir: str | Path):
        self.kb_dir = Path(kb_dir)
        self.articles: list[Article] = []
        self._idf: dict[str, float] = {}
        self._load()

    def _load(self) -> None:
        if not self.kb_dir.is_dir():
            return
        for path in sorted(self.kb_dir.glob("*.md")):
            body = path.read_text(encoding="utf-8")
            title = _extract_title(body, path.stem)
            # Title terms count three times: titles are curated summaries.
            terms = tokenize(body) + tokenize(title) * 2
            self.articles.append(Article(
                title=title, path=path, body=body,
                checklist=_extract_checklist(body), term_freq=Counter(terms),
            ))
        n = len(self.articles)
        doc_freq: Counter = Counter()
        for article in self.articles:
            doc_freq.update(article.term_freq.keys())
        self._idf = {
            term: math.log((1 + n) / (1 + df)) + 1.0
            for term, df in doc_freq.items()
        }

    def _vector(self, term_freq: Counter) -> dict[str, float]:
        return {t: (1 + math.log(c)) * self._idf.get(t, 1.0)
                for t, c in term_freq.items()}

    def search(self, query: str, top_k: int = 3) -> list[KBHit]:
        if not self.articles:
            return []
        query_vec = self._vector(Counter(tokenize(query)))
        if not query_vec:
            return []
        query_norm = math.sqrt(sum(v * v for v in query_vec.values())) or 1.0
        hits: list[KBHit] = []
        for article in self.articles:
            doc_vec = self._vector(article.term_freq)
            dot = sum(query_vec[t] * doc_vec.get(t, 0.0) for t in query_vec)
            doc_norm = math.sqrt(sum(v * v for v in doc_vec.values())) or 1.0
            score = dot / (query_norm * doc_norm)
            if score > 0:
                hits.append(KBHit(
                    title=article.title, path=f"{self.kb_dir.name}/{article.path.name}",
                    score=round(score, 4), snippet=_snippet(article.body),
                    checklist=article.checklist,
                ))
        hits.sort(key=lambda h: (-h.score, h.title))
        return hits[:top_k]


def _extract_title(body: str, fallback: str) -> str:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback.replace("-", " ").title()


def _extract_checklist(body: str) -> list[str]:
    """Pull bullet items from the 'Diagnostic checklist' section, if present."""
    items: list[str] = []
    in_section = False
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            in_section = "checklist" in stripped.lower()
            continue
        if in_section and stripped.startswith(("- ", "* ")):
            item = stripped[2:].strip()
            item = re.sub(r"^\[[ xX]\]\s*", "", item)
            if item:
                items.append(item)
    return items


def _snippet(body: str, limit: int = 180) -> str:
    for line in body.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith(("#", "-", "|", ">")):
            return stripped[:limit]
    return ""

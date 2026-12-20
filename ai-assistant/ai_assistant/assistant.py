"""Document Q&A assistant — LEARNING DEMO.

Generative AI / LLMs / RAG / embeddings / vector databases are a learning
focus, not production experience. This module demonstrates the retrieval
half of RAG honestly and locally:

- documents are split into chunks,
- chunks are embedded as TF-IDF vectors (scikit-learn),
- a question is embedded the same way and the closest chunks are
  retrieved by cosine similarity (a tiny in-memory "vector store"),
- the answer is extractive: the best-matching chunks, with sources.

No paid API key is needed. If OPENAI_API_KEY is set, ``answer()`` notes
that an LLM could rephrase the retrieved context (LangChain/OpenAI
integration point) — but the demo never requires it and never fakes an
LLM response.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def chunk_text(text: str, max_chars: int = 600) -> list[str]:
    """Split markdown-ish text into heading-aware chunks."""
    text = re.sub(r"^# .*\n", "", text.strip())  # drop document title line
    sections = re.split(r"\n(?=## )", text)
    chunks: list[str] = []
    for section in sections:
        section = section.strip()
        while len(section) > max_chars:
            cut = section.rfind(". ", 0, max_chars)
            cut = cut + 1 if cut > 100 else max_chars
            chunks.append(section[:cut].strip())
            section = section[cut:].strip()
        if section:
            chunks.append(section)
    return chunks


class TfidfVectorStore:
    """Minimal in-memory vector store over TF-IDF embeddings."""

    def __init__(self, chunks: list[str]):
        from sklearn.feature_extraction.text import TfidfVectorizer

        self.chunks = chunks
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.matrix = self.vectorizer.fit_transform(chunks)

    def search(self, query: str, top_k: int = 3) -> list[dict]:
        from sklearn.metrics.pairwise import cosine_similarity

        query_vec = self.vectorizer.transform([query])
        scores = cosine_similarity(query_vec, self.matrix)[0]
        ranked = sorted(range(len(self.chunks)), key=lambda i: scores[i], reverse=True)
        return [
            {"chunk": self.chunks[i], "score": round(float(scores[i]), 4)}
            for i in ranked[:top_k] if scores[i] > 0
        ]


class DocumentAssistant:
    def __init__(self, knowledge_base: str | None = None):
        if knowledge_base is None:
            knowledge_base = (DATA_DIR / "knowledge_base.md").read_text(encoding="utf-8")
        self.store = TfidfVectorStore(chunk_text(knowledge_base))

    def answer(self, question: str, top_k: int = 3) -> dict:
        hits = self.store.search(question, top_k=top_k)
        if not hits:
            return {
                "question": question,
                "answer": "I could not find anything about that in the sample documents.",
                "sources": [],
                "method": "tfidf-retrieval (learning demo)",
            }
        best = re.sub(r"^## .*\n", "", hits[0]["chunk"])
        # Extractive answer: first sentences of the best chunk.
        sentences = re.split(r"(?<=[.!?])\s+", best.replace("\n", " "))
        answer = " ".join(sentences[:3]).strip()
        result = {
            "question": question,
            "answer": answer,
            "sources": hits,
            "method": "tfidf-retrieval (learning demo, no LLM call)",
        }
        if os.getenv("OPENAI_API_KEY"):
            result["llm_note"] = (
                "OPENAI_API_KEY is set: in a full RAG setup an LLM (optionally via "
                "LangChain) would rephrase these retrieved chunks. This demo stays "
                "extractive so answers remain traceable to sources."
            )
        return result

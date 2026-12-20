"""FastAPI app for the AI assistant learning demo.

Run:  uvicorn ai_assistant.api:app --port 8002
"""

from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from .assistant import DocumentAssistant

app = FastAPI(
    title="AI Document Assistant (Learning Demo)",
    version="1.0.0",
    description="TF-IDF retrieval Q&A over sample docs. Learning demo — not production GenAI.",
)
_assistant = DocumentAssistant()


class AskRequest(BaseModel):
    question: str
    top_k: int = 3


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "app": "AI Document Assistant (Learning Demo)"}


@app.post("/ask")
def ask(request: AskRequest) -> dict:
    return _assistant.answer(request.question, top_k=request.top_k)

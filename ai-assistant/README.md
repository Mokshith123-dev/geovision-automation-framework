# AI Document Assistant — Learning Demo

> **Honest label:** Generative AI, LLMs, prompt engineering, RAG,
> LangChain, embeddings and vector databases are a **learning focus**, not
> production experience. This module demonstrates the concepts locally and
> traceably.

A document Q&A assistant over the portfolio's own sample documentation:

1. Documents are split into chunks.
2. Chunks are embedded as **TF-IDF vectors** (scikit-learn).
3. A question is embedded the same way; closest chunks are retrieved by
   **cosine similarity** from a tiny in-memory vector store — the same
   retrieval idea behind RAG and vector databases.
4. The answer is **extractive** (from the best chunk, with sources), so
   nothing is hallucinated and no paid API key is needed.

Optional integration point: if `OPENAI_API_KEY` is set, the response notes
where an LLM (optionally via LangChain) would rephrase retrieved context in
a full RAG setup. The demo never requires it and never fakes an LLM reply.

![AI assistant demo (sample data)](docs/images/ai-assistant.png)

## Run

```bash
pip install -r ../requirements.txt
python -m ai_assistant.cli "How does GeoVision validate GeoJSON data?"
uvicorn ai_assistant.api:app --port 8002
curl -X POST http://localhost:8002/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How are Excel rows validated before MySQL upload?"}'
```

## Tests

```bash
python -m pytest -q tests
```

## What this demonstrates (learning)

Embeddings, vector search, chunking, retrieval-augmented generation
architecture, prompt/context design, and honest evaluation of answers
against sources — the building blocks for LLM applications.

from fastapi.testclient import TestClient

from ai_assistant.api import app
from ai_assistant.assistant import DocumentAssistant, chunk_text

assistant = DocumentAssistant()
client = TestClient(app)


def test_chunking_keeps_sections():
    chunks = chunk_text("## One\nAlpha text.\n\n## Two\nBeta text.")
    assert len(chunks) == 2
    assert "Alpha" in chunks[0]


def test_answers_geovision_question_with_sources():
    result = assistant.answer("How does GeoVision validate GeoJSON and KML data?")
    assert "GeoJSON" in result["answer"]
    assert result["sources"]
    assert result["sources"][0]["score"] > 0
    assert "learning demo" in result["method"]


def test_answers_excel_question():
    result = assistant.answer("How are Excel rows validated before MySQL upload?")
    assert "Excel" in result["answer"] or "Pandas" in result["answer"]


def test_unknown_question_is_honest():
    result = assistant.answer("What is the capital of Mars colony seven?")
    assert result["sources"] == [] or "could not find" in result["answer"]


def test_api_ask_endpoint():
    response = client.post("/ask", json={"question": "What fraud checks are demonstrated?"})
    assert response.status_code == 200
    assert "debit card" in response.json()["answer"].lower()

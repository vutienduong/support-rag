from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_agent_ui_page() -> None:
    response = client.get("/agent")
    assert response.status_code == 200
    assert "Internal Support Copilot - Agent Console" in response.text


def test_ingest_and_query_flow() -> None:
    ingest_response = client.post("/ingest/sample")
    assert ingest_response.status_code == 200
    assert ingest_response.json()["ingested_documents"] > 0

    query_response = client.post(
        "/query",
        json={
            "question": "Why backup job fails on Windows Server 2019?",
            "top_k": 5,
        },
    )
    assert query_response.status_code == 200
    payload = query_response.json()
    assert payload["retrieved_count"] > 0
    assert isinstance(payload["citations"], list)


def test_evaluation_metrics() -> None:
    client.post("/ingest/sample")

    response = client.post(
        "/evaluate",
        json={
            "question": "Why backup job fails on Windows Server 2019?",
            "expected_doc_ids": [
                "incident-win2019-backup-vss",
                "runbook-win-backup-troubleshoot",
            ],
            "top_k": 5,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert 0.0 <= payload["groundedness"] <= 1.0
    assert 0.0 <= payload["hallucination_rate"] <= 1.0

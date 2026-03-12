import json

from fastapi.testclient import TestClient

from app.main import app, auth_service, settings


client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_agent_ui_page() -> None:
    response = client.get("/agent")
    assert response.status_code == 200
    assert "Internal Support Copilot - Agent Console" in response.text


def test_auth_me_default_dev_mode() -> None:
    response = client.get("/auth/me")
    assert response.status_code == 200
    payload = response.json()
    assert payload["username"] == "local-dev"
    assert payload["role"] == "admin"
    assert payload["auth_enabled"] is False


def test_rbac_with_auth_enabled() -> None:
    original_auth_enabled = settings.auth_enabled
    original_auth_tokens = settings.auth_tokens

    settings.auth_enabled = True
    settings.auth_tokens = json.dumps(
        {
            "viewer-token": {"username": "viewer-u", "role": "viewer"},
            "admin-token": {"username": "admin-u", "role": "admin"},
        }
    )
    auth_service.reload()

    try:
        no_auth = client.post("/ingest/sample")
        assert no_auth.status_code == 401

        viewer_auth = client.post("/ingest/sample", headers={"Authorization": "Bearer viewer-token"})
        assert viewer_auth.status_code == 403

        admin_auth = client.post("/ingest/sample", headers={"Authorization": "Bearer admin-token"})
        assert admin_auth.status_code == 200

        viewer_query = client.post(
            "/query",
            headers={"Authorization": "Bearer viewer-token"},
            json={"question": "backup failure windows server", "top_k": 3},
        )
        assert viewer_query.status_code == 200

        viewer_feedback = client.post(
            "/feedback",
            headers={"Authorization": "Bearer viewer-token"},
            json={
                "question": "q",
                "answer": "a",
                "rating": 3,
            },
        )
        assert viewer_feedback.status_code == 403
    finally:
        settings.auth_enabled = original_auth_enabled
        settings.auth_tokens = original_auth_tokens
        auth_service.reload()


def test_sync_run_endpoint() -> None:
    response = client.post("/sync/run")
    assert response.status_code == 200
    payload = response.json()
    assert payload["sources_processed"] >= 0
    assert payload["documents_seen"] >= 0
    assert payload["documents_ingested"] >= 0
    assert payload["chunks_ingested"] >= 0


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

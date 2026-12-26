import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_create_and_get_analysis():
    """Test POST /api/v1/analyses and GET /api/v1/analyses/{id}."""
    uid = uuid.uuid4().hex[:6]
    # First ensure a repository exists
    repo_res = client.post(
        "/api/v1/repositories",
        json={
            "github_url": f"https://github.com/encode/uvicorn-{uid}",
            "name": f"uvicorn-{uid}",
            "owner": "encode",
            "branch": "master",
            "language": "Python",
        },
    )
    repo_id = repo_res.json()["id"]

    try:
        # 1. Create Analysis
        analysis_payload = {
            "repository_id": repo_id,
            "status": "pending",
        }
        create_res = client.post("/api/v1/analyses", json=analysis_payload)
        assert create_res.status_code == 201
        analysis_data = create_res.json()
        assert analysis_data["id"] is not None
        assert analysis_data["repository_id"] == repo_id
        assert analysis_data["status"] == "pending"
        analysis_id = analysis_data["id"]

        try:
            # 2. Get Analysis by ID
            get_res = client.get(f"/api/v1/analyses/{analysis_id}")
            assert get_res.status_code == 200
            get_data = get_res.json()
            assert get_data["id"] == analysis_id
            assert get_data["repository_id"] == repo_id
            assert get_data["status"] == "pending"
        finally:
            client.delete(f"/api/v1/analyses/{analysis_id}")
    finally:
        client.delete(f"/api/v1/repositories/{repo_id}")


def test_create_analysis_invalid_repository_returns_404():
    """Test creating an analysis with a non-existent repository ID returns 404."""
    payload = {
        "repository_id": 999999,
        "status": "pending",
    }
    res = client.post("/api/v1/analyses", json=payload)
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


def test_get_nonexistent_analysis_returns_404():
    """Test GET /api/v1/analyses/{id} with invalid ID returns 404."""
    res = client.get("/api/v1/analyses/999999")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


def test_list_analyses():
    """Test GET /api/v1/analyses with filtering."""
    res = client.get("/api/v1/analyses")
    assert res.status_code == 200
    analyses = res.json()
    assert isinstance(analyses, list)

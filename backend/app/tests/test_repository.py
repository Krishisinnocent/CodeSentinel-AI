import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_create_and_get_repository():
    """Test POST /api/v1/repositories and GET /api/v1/repositories/{id}."""
    uid = uuid.uuid4().hex[:6]
    payload = {
        "github_url": f"https://github.com/fastapi/fastapi-{uid}",
        "name": f"fastapi-{uid}",
        "owner": "fastapi",
        "branch": "master",
        "language": "Python",
    }
    # 1. Create repository
    res = client.post("/api/v1/repositories", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert data["id"] is not None
    assert data["github_url"] == payload["github_url"]
    assert data["name"] == payload["name"]
    assert data["owner"] == "fastapi"
    assert data["branch"] == "master"
    assert data["language"] == "Python"
    assert data["project_id"] is not None
    assert "created_at" in data
    repo_id = data["id"]

    try:
        # 2. Get repository by ID
        get_res = client.get(f"/api/v1/repositories/{repo_id}")
        assert get_res.status_code == 200
        get_data = get_res.json()
        assert get_data["id"] == repo_id
        assert get_data["name"] == payload["name"]
        assert get_data["owner"] == "fastapi"
    finally:
        client.delete(f"/api/v1/repositories/{repo_id}")


def test_list_repositories():
    """Test GET /api/v1/repositories with filtering."""
    uid = uuid.uuid4().hex[:6]
    res_create = client.post(
        "/api/v1/repositories",
        json={
            "github_url": f"https://github.com/pallets/flask-{uid}",
            "name": f"flask-{uid}",
            "owner": f"pallets-{uid}",
            "branch": "main",
            "language": "Python",
        },
    )
    repo_id = res_create.json()["id"]

    try:
        res = client.get("/api/v1/repositories")
        assert res.status_code == 200
        repos = res.json()
        assert isinstance(repos, list)
        assert any(r["id"] == repo_id for r in repos)

        # Filter by owner
        res_filtered = client.get(f"/api/v1/repositories?owner=pallets-{uid}")
        assert res_filtered.status_code == 200
        filtered_repos = res_filtered.json()
        assert len(filtered_repos) >= 1
        assert all(r["owner"] == f"pallets-{uid}" for r in filtered_repos)
    finally:
        client.delete(f"/api/v1/repositories/{repo_id}")


def test_get_nonexistent_repository_returns_404():
    """Test GET /api/v1/repositories/{id} with invalid ID returns 404."""
    res = client.get("/api/v1/repositories/999999")
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


def test_duplicate_repository_returns_400():
    """Test registering the same repo URL in the same project returns 400 Bad Request."""
    uid = uuid.uuid4().hex[:6]
    payload = {
        "github_url": f"https://github.com/psf/requests-{uid}",
        "name": f"requests-{uid}",
        "owner": "psf",
        "branch": "main",
        "language": "Python",
    }
    res1 = client.post("/api/v1/repositories", json=payload)
    assert res1.status_code == 201
    repo_id = res1.json()["id"]

    try:
        res2 = client.post("/api/v1/repositories", json=payload)
        assert res2.status_code == 400
        assert "already registered" in res2.json()["detail"].lower()
    finally:
        client.delete(f"/api/v1/repositories/{repo_id}")

"""POST /audits: URL -> repository -> analysis -> queued job (Celery and GitHub are faked)."""
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models.repository import Repository
from app.models.scan import Analysis

client = TestClient(app)


class FakeTask:
    id = "fake-task-id"


@pytest.fixture
def fake_queue(monkeypatch):
    sent = []
    monkeypatch.setattr("app.workers.audit_tasks.run_analysis.delay", lambda analysis_id: sent.append(analysis_id) or FakeTask())
    return sent


def _fake_github(monkeypatch, branch="trunk"):
    def info(url):
        owner, name = url.rstrip("/").split("/")[-2:]
        return {"owner": owner, "name": name, "default_branch": branch, "language": "Python"}
    monkeypatch.setattr("app.services.repository_service.get_repository_info", info)


def _cleanup(repo_id):
    client.delete(f"/api/v1/repositories/{repo_id}")


def test_post_audit_creates_repository_analysis_and_queues(monkeypatch, fake_queue):
    _fake_github(monkeypatch)
    url = f"https://github.com/acme/audit-{uuid.uuid4().hex[:6]}"
    res = client.post("/api/v1/audits", json={"repo_url": url})
    assert res.status_code == 202
    body = res.json()
    try:
        assert body["status"] == "queued" and body["task_id"] == "fake-task-id"
        assert fake_queue == [body["analysis_id"]]

        db = SessionLocal()
        try:
            repo = db.query(Repository).filter(Repository.id == body["repository_id"]).one()
            analysis = db.query(Analysis).filter(Analysis.id == body["analysis_id"]).one()
            assert (repo.github_url, repo.branch, repo.language) == (url, "trunk", "Python")
            assert analysis.status == "queued"
        finally:
            db.close()

        # same URL again: re-uses the repository, creates a second analysis
        again = client.post("/api/v1/audits", json={"repo_url": url + "/"}).json()
        assert again["repository_id"] == body["repository_id"] and again["analysis_id"] != body["analysis_id"]
    finally:
        _cleanup(body["repository_id"])


@pytest.mark.parametrize("bad", ["https://gitlab.com/a/b", "https://github.com/onlyowner", "https://github.com/a/b/tree/main"])
def test_post_audit_rejects_non_repository_urls(bad, fake_queue):
    assert client.post("/api/v1/audits", json={"repo_url": bad}).status_code == 400
    assert fake_queue == []


def test_post_audit_unknown_repository_is_404(monkeypatch, fake_queue):
    def missing(url):
        raise ValueError("Repository not found or not accessible")
    monkeypatch.setattr("app.services.repository_service.get_repository_info", missing)
    assert client.post("/api/v1/audits", json={"repo_url": "https://github.com/acme/nope-xyz"}).status_code == 404


def test_post_audit_survives_github_api_outage(monkeypatch, fake_queue):
    def down(url):
        raise httpx.ConnectError("no route")
    monkeypatch.setattr("app.services.repository_service.get_repository_info", down)
    url = f"https://github.com/acme/outage-{uuid.uuid4().hex[:6]}"
    res = client.post("/api/v1/audits", json={"repo_url": url})
    assert res.status_code == 202
    _cleanup(res.json()["repository_id"])


def test_post_audit_when_redis_is_down_returns_503_and_marks_failed(monkeypatch):
    _fake_github(monkeypatch)
    def boom(analysis_id):
        raise ConnectionError("redis down")
    monkeypatch.setattr("app.workers.audit_tasks.run_analysis.delay", boom)
    url = f"https://github.com/acme/redis-{uuid.uuid4().hex[:6]}"
    res = client.post("/api/v1/audits", json={"repo_url": url})
    assert res.status_code == 503
    db = SessionLocal()
    try:
        repo = db.query(Repository).filter(Repository.github_url == url).one()
        analysis = db.query(Analysis).filter(Analysis.repository_id == repo.id).one()
        assert analysis.status == "failed" and "redis down" in analysis.error_message
        rid = repo.id
    finally:
        db.close()
    _cleanup(rid)

import uuid
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models.issue import Finding

client = TestClient(app)


def _make_repo_and_analysis(score=None):
    uid = uuid.uuid4().hex[:6]
    repo = client.post(
        "/api/v1/repositories",
        json={
            "github_url": f"https://github.com/acme/demo-{uid}",
            "name": f"demo-{uid}",
            "owner": "acme",
        },
    ).json()
    analysis = client.post(
        "/api/v1/analyses",
        json={"repository_id": repo["id"], "status": "completed", "score": score},
    ).json()
    return repo, analysis


def _add_findings(analysis_id):
    db = SessionLocal()
    try:
        for sev, line in [("high", 10), ("low", 20), ("high", 30)]:
            db.add(
                Finding(
                    analysis_id=analysis_id,
                    tool="bandit",
                    rule_id="python.B101.assert-used",
                    severity=sev,
                    file_path="app/main.py",
                    line_start=line,
                    message="Test finding",
                )
            )
        db.commit()
    finally:
        db.close()


def test_analysis_score_roundtrip_and_validation():
    repo, analysis = _make_repo_and_analysis(score=84)
    try:
        assert analysis["score"] == 84
        assert client.get(f"/api/v1/analyses/{analysis['id']}").json()["score"] == 84

        bad = client.post(
            "/api/v1/analyses", json={"repository_id": repo["id"], "score": 101}
        )
        assert bad.status_code == 422
    finally:
        client.delete(f"/api/v1/repositories/{repo['id']}")


def test_list_findings_for_analysis_and_filter():
    repo, analysis = _make_repo_and_analysis()
    try:
        _add_findings(analysis["id"])

        res = client.get(f"/api/v1/analyses/{analysis['id']}/findings")
        assert res.status_code == 200
        assert len(res.json()) == 3

        high = client.get(
            f"/api/v1/analyses/{analysis['id']}/findings", params={"severity": "HIGH"}
        ).json()
        assert len(high) == 2
        assert all(f["severity"] == "high" for f in high)

        assert client.get("/api/v1/analyses/99999999/findings").status_code == 404
    finally:
        client.delete(f"/api/v1/repositories/{repo['id']}")


def test_list_findings_global_with_filters():
    repo, analysis = _make_repo_and_analysis()
    try:
        _add_findings(analysis["id"])

        res = client.get("/api/v1/findings", params={"analysis_id": analysis["id"]})
        assert res.status_code == 200
        assert len(res.json()) == 3

        low = client.get(
            "/api/v1/findings",
            params={"analysis_id": analysis["id"], "severity": "low"},
        ).json()
        assert len(low) == 1 and low[0]["line_start"] == 20

        assert (
            client.get(
                "/api/v1/findings", params={"analysis_id": analysis["id"], "tool": "nope"}
            ).json()
            == []
        )
    finally:
        # cascades to analyses and findings
        client.delete(f"/api/v1/repositories/{repo['id']}")

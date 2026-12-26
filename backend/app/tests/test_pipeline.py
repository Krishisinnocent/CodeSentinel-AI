"""Pipeline tests: analyzers -> AnalysisService.save_results -> database (no network, no Celery)."""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.analyzers.base import Analyzer, AnalyzerError, CommonFinding
from app.core.database import SessionLocal
from app.main import app
from app.models.issue import Finding
from app.models.scan import Analysis
from app.services.analysis_service import AnalysisService
from app.services.pipeline import run_analysis_pipeline

client = TestClient(app)


class FakeAnalyzer(Analyzer):
    def __init__(self, name, findings=None, error=None):
        self.name, self._findings, self._error = name, findings or [], error

    def run(self, repo_path):
        if self._error:
            raise AnalyzerError(self._error)
        return self._findings


def _finding(**kw):
    base = dict(tool="semgrep", rule_id="python-eval-exec", severity="high", file_path="a.py", line_start=3,
                line_end=3, message="eval is bad", category="dangerous_function", code_snippet="eval(x)")
    base.update(kw)
    return CommonFinding(**base)


@pytest.fixture
def analysis_id():
    uid = uuid.uuid4().hex[:6]
    repo = client.post("/api/v1/repositories", json={
        "github_url": f"https://github.com/acme/pipe-{uid}", "name": f"pipe-{uid}", "owner": "acme"}).json()
    analysis = client.post("/api/v1/analyses", json={"repository_id": repo["id"]}).json()
    yield analysis["id"]
    client.delete(f"/api/v1/repositories/{repo['id']}")


def _analysis(aid):
    db = SessionLocal()
    try:
        a = db.query(Analysis).filter(Analysis.id == aid).one()
        n = db.query(Finding).filter(Finding.analysis_id == aid).count()
        return a.status, a.score, a.error_message, a.started_at, a.completed_at, n
    finally:
        db.close()


def test_pipeline_saves_findings_and_completes(analysis_id, tmp_path):
    out = run_analysis_pipeline(analysis_id, tmp_path, [FakeAnalyzer("semgrep", [_finding(), _finding(line_start=9)])])
    assert out["status"] == "completed" and out["findings"] == 2
    status, score, err, started, completed, n = _analysis(analysis_id)
    assert (status, n, err) == ("completed", 2, None)
    assert 0 < score < 100 and started and completed

    rows = client.get(f"/api/v1/analyses/{analysis_id}/findings").json()
    assert rows[0]["category"] == "dangerous_function" and rows[0]["code_snippet"] == "eval(x)"
    summary = client.get(f"/api/v1/analyses/{analysis_id}/summary").json()
    assert summary["total"] == 2 and summary["by_severity"] == {"high": 2} and summary["by_tool"] == {"semgrep": 2}


def test_rerunning_an_analysis_replaces_findings_instead_of_duplicating(analysis_id, tmp_path):
    for _ in range(2):
        run_analysis_pipeline(analysis_id, tmp_path, [FakeAnalyzer("semgrep", [_finding()])])
    assert _analysis(analysis_id)[5] == 1


def test_partial_analyzer_failure_still_completes_with_a_note(analysis_id, tmp_path):
    run_analysis_pipeline(analysis_id, tmp_path, [FakeAnalyzer("semgrep", [_finding()]), FakeAnalyzer("bandit", error="boom")])
    status, _, err, _, _, n = _analysis(analysis_id)
    assert status == "completed" and n == 1 and "bandit" in err and "boom" in err


def test_all_analyzers_failing_marks_the_analysis_failed(analysis_id, tmp_path):
    with pytest.raises(RuntimeError):
        run_analysis_pipeline(analysis_id, tmp_path, [FakeAnalyzer("semgrep", error="x"), FakeAnalyzer("ruff", error="y")])
    status, _, err, _, completed, n = _analysis(analysis_id)
    assert status == "failed" and "All analyzers failed" in err and completed and n == 0


def test_unknown_analysis_id_raises():
    with pytest.raises(LookupError):
        run_analysis_pipeline(99999999, None, [])


def test_save_results_is_atomic(analysis_id, monkeypatch):
    """If storing findings blows up halfway, the analysis must not end up half-saved."""
    db = SessionLocal()
    try:
        monkeypatch.setattr("app.services.analysis_service.FindingService.bulk_create",
                            lambda *a, **k: (_ for _ in ()).throw(RuntimeError("db down")))
        with pytest.raises(RuntimeError):
            AnalysisService.save_results(db, analysis_id, [_finding()])
    finally:
        db.close()
    status, _, _, _, _, n = _analysis(analysis_id)
    assert status != "completed" and n == 0


def test_nul_bytes_in_snippets_do_not_break_saving(analysis_id, tmp_path):
    """Regression: analyzing django failed on PostgreSQL with 'string literal cannot contain NUL'."""
    f = _finding(code_snippet="a\x00b = 1", message="msg\x00")
    run_analysis_pipeline(analysis_id, tmp_path, [FakeAnalyzer("semgrep", [f])])
    row = client.get(f"/api/v1/analyses/{analysis_id}/findings").json()[0]
    assert row["code_snippet"] == "ab = 1" and row["message"] == "msg"

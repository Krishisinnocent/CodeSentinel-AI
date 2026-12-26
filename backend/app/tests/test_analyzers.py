import os
from pathlib import Path

import pytest

from app.analyzers.base import AnalyzerError, CommonFinding, find_binary
from app.analyzers.bandit import normalize_bandit
from app.analyzers.normalizer import attach_snippets, compute_score, deduplicate
from app.analyzers.ruff import normalize_ruff
from app.analyzers.runner import run_analyzers
from app.analyzers.semgrep import normalize_semgrep

VULN_PY = '''import os
import json

DB_PASSWORD = "SuperSecret123!"

def get_user(cursor, name):
    cursor.execute(f"SELECT * FROM users WHERE name = '{name}'")

def run(user_input):
    eval(user_input)
'''


def cf(**kw):
    base = dict(tool="semgrep", rule_id="r", severity="high", file_path="a.py", line_start=1,
                line_end=1, message="m", category="dangerous_function")
    base.update(kw)
    return CommonFinding(**base)


# --------------------------------------------------------------------- normalizers
def test_normalize_semgrep_maps_severity_category_and_strips_rule_prefix(tmp_path):
    data = {"results": [{
        "check_id": "home.me.app.analyzers.rules.python-sql-injection",
        "path": "app/db.py", "start": {"line": 10}, "end": {"line": 11},
        "extra": {"message": "bad sql", "severity": "ERROR", "metadata": {"category": "sql_injection"}},
    }, {
        "check_id": "generic.secrets.aws-key", "path": "x.env", "start": {"line": 1}, "end": {"line": 1},
        "extra": {"message": "key", "severity": "ERROR", "metadata": {"cs_severity": "critical"}},
    }]}
    a, b = normalize_semgrep(data, tmp_path)
    assert (a.rule_id, a.severity, a.category, a.line_start, a.line_end) == ("python-sql-injection", "high", "sql_injection", 10, 11)
    assert b.severity == "critical" and b.category == "hardcoded_secret"  # guessed from the rule id


def test_normalize_ruff_skips_syntax_errors_and_classifies(tmp_path):
    data = [
        {"code": "F401", "message": "unused", "filename": str(tmp_path / "pkg" / "m.py"),
         "location": {"row": 3}, "end_location": {"row": 3}},
        {"code": None, "message": "SyntaxError", "filename": "bad.py", "location": {"row": 1}, "end_location": {"row": 1}},
    ]
    out = normalize_ruff(data, tmp_path)
    assert len(out) == 1
    assert (out[0].file_path, out[0].category, out[0].severity) == ("pkg/m.py", "unused_import", "low")


def test_normalize_bandit(tmp_path):
    data = {"results": [{
        "test_id": "B608", "test_name": "hardcoded_sql_expressions", "issue_severity": "MEDIUM",
        "issue_text": "Possible SQL injection", "filename": "./app/q.py", "line_number": 5, "line_range": [5, 6],
    }, {
        "test_id": "B105", "test_name": "hardcoded_password_string", "issue_severity": "LOW",
        "issue_text": "pw", "filename": "./app/q.py", "line_number": 9, "line_range": [9],
    }]}
    sql, pw = normalize_bandit(data, tmp_path)
    assert (sql.category, sql.severity, sql.file_path, sql.line_end) == ("sql_injection", "medium", "app/q.py", 6)
    assert pw.category == "hardcoded_secret"


# --------------------------------------------------------------------- post-processing
def test_deduplicate_keeps_one_tool_per_line_and_category():
    findings = [
        cf(tool="bandit", severity="medium"),
        cf(tool="semgrep", severity="high"),
        cf(tool="semgrep", severity="high", rule_id="other-rule"),   # same tool: both kept
        cf(tool="ruff", category="code_smell"),                       # non-security: never merged
        cf(tool="ruff", category="code_smell", rule_id="F841"),
    ]
    out = deduplicate(findings)
    assert sorted((f.tool, f.rule_id) for f in out) == sorted([
        ("semgrep", "r"), ("semgrep", "other-rule"), ("ruff", "r"), ("ruff", "F841")])


def test_deduplicate_tie_prefers_semgrep():
    out = deduplicate([cf(tool="bandit"), cf(tool="semgrep")])
    assert [f.tool for f in out] == ["semgrep"]


def test_snippet_has_context_and_masks_secrets(tmp_path):
    (tmp_path / "a.py").write_text('x = 1\nPASSWORD = "SuperSecret123!"\nkey = "AKIAIOSFODNN7EXAMPLE"\ny = 2\n')
    f = cf(category="hardcoded_secret", line_start=2, line_end=2)
    attach_snippets([f], tmp_path)
    assert "SuperSecret123" not in f.code_snippet and "AKIAIOSFODNN7EXAMPLE" not in f.code_snippet
    assert "x = 1" in f.code_snippet and "y = 2" in f.code_snippet


def test_snippet_does_not_follow_symlink_outside_checkout(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("TOP SECRET\n")
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "link.py").symlink_to(outside)
    f = cf(file_path="link.py")
    attach_snippets([f], repo)
    assert f.code_snippet is None


def test_compute_score_is_bounded_and_monotonic():
    assert compute_score([]) == 100
    one = compute_score([cf(severity="critical")])
    many = compute_score([cf(severity="high")] * 30)
    assert 0 < many < one < 100


# --------------------------------------------------------------------- real tools
def _have_tools():
    try:
        for t in ("semgrep", "ruff", "bandit"):
            find_binary(t)
        return True
    except AnalyzerError:
        return False


@pytest.mark.skipif(not _have_tools(), reason="semgrep/ruff/bandit not installed")
def test_all_three_analyzers_on_a_vulnerable_project(tmp_path):
    (tmp_path / "vuln.py").write_text(VULN_PY)
    result = run_analyzers(tmp_path)
    assert all(v.startswith("ok") for v in result.tool_status.values()), result.tool_status
    found = {(f.category, f.line_start) for f in result.findings}
    assert ("hardcoded_secret", 4) in found
    assert ("sql_injection", 7) in found
    assert ("dangerous_function", 10) in found
    assert ("unused_import", 1) in found
    assert any(f.tool == "ruff" for f in result.findings)
    assert all(f.code_snippet for f in result.findings)
    # the secret value must not survive into stored snippets
    assert not any("SuperSecret123" in (f.code_snippet or "") for f in result.findings)


def test_one_failing_analyzer_does_not_lose_the_others(tmp_path):
    from app.analyzers.base import Analyzer

    class Boom(Analyzer):
        name = "boom"
        def run(self, repo_path):
            raise AnalyzerError("kaput")

    class Fine(Analyzer):
        name = "fine"
        def run(self, repo_path):
            return [cf(tool="fine")]

    result = run_analyzers(tmp_path, [Boom(), Fine()])
    assert result.tool_status["boom"].startswith("error") and result.tool_status["fine"].startswith("ok")
    assert len(result.findings) == 1 and not result.all_failed

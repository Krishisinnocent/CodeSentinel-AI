import json
import uuid

from fastapi.testclient import TestClient

from app.agents.security_agent import MAX_SNIPPET_LINES, AgentInput, SecurityAgent, SecurityAssessment
from app.core.database import SessionLocal
from app.main import app
from app.models.issue import Finding
from app.services.ai import AIProvider, ProviderManager

client = TestClient(app)

GOOD = json.dumps({
    "explanation": "User input reaches eval(), so an attacker can run code.",
    "severity": "critical", "confidence": 0.9,
    "suggested_fix": "Use ast.literal_eval(user_input).",
})


class Recorder(AIProvider):
    name, model = "fake", "fake-1"

    def __init__(self, reply=GOOD):
        self.reply, self.prompts, self.systems = reply, [], []

    async def _complete_json(self, prompt, schema, system, temperature):
        self.prompts.append(prompt)
        self.systems.append(system)
        return self.reply


def item(**kw):
    base = dict(tool="semgrep", rule_id="python-eval-exec", category="dangerous_function", tool_severity="high",
                file_path="app/x.py", line_start=10, line_end=10, message="eval() runs arbitrary code",
                code_snippet="def f(user_input):\n    return eval(user_input)")
    base.update(kw)
    return AgentInput(**base)


def test_agent_returns_explanation_severity_confidence_fix():
    provider = Recorder()
    out = SecurityAgent(ProviderManager([provider])).analyze_sync(item())
    a = out.data
    assert isinstance(a, SecurityAssessment)
    assert a.severity == "critical" and a.confidence == 0.9
    assert a.explanation and a.suggested_fix


def test_prompt_contains_finding_and_snippet_only():
    provider = Recorder()
    SecurityAgent(ProviderManager([provider])).analyze_sync(item())
    prompt = provider.prompts[0]
    for expected in ("python-eval-exec", "app/x.py", "line 10", "return eval(user_input)", "eval() runs arbitrary code"):
        assert expected in prompt
    assert "untrusted" in provider.systems[0].lower()


def test_snippet_is_truncated_and_secrets_are_masked():
    big = "\n".join(f"line_{i} = {i}" for i in range(500)) + '\nPASSWORD = "SuperSecret123!"'
    prompt = SecurityAgent.build_prompt(item(code_snippet=big))
    assert f"line_{MAX_SNIPPET_LINES - 1} " in prompt and f"line_{MAX_SNIPPET_LINES + 5} " not in prompt
    assert len(prompt) < 5000

    prompt = SecurityAgent.build_prompt(item(code_snippet='token = "ghp_' + "a" * 36 + '"\nPASSWORD = "SuperSecret123!"'))
    assert "SuperSecret123" not in prompt and "ghp_" not in prompt


def test_invalid_model_output_is_rejected_after_repair_attempt():
    bad = json.dumps({"explanation": "x", "severity": "catastrophic", "confidence": 7, "suggested_fix": "y"})
    manager = ProviderManager([Recorder(bad)])
    try:
        SecurityAgent(manager).analyze_sync(item())
        raise AssertionError("expected failure")
    except Exception as exc:
        assert "All providers failed" in str(exc)


def _make_finding():
    uid = uuid.uuid4().hex[:6]
    repo = client.post("/api/v1/repositories", json={
        "github_url": f"https://github.com/acme/agent-{uid}", "name": f"agent-{uid}", "owner": "acme"}).json()
    analysis = client.post("/api/v1/analyses", json={"repository_id": repo["id"]}).json()
    db = SessionLocal()
    try:
        f = Finding(analysis_id=analysis["id"], tool="semgrep", rule_id="python-eval-exec", severity="high",
                    file_path="a.py", line_start=2, message="eval", category="dangerous_function",
                    code_snippet="x = eval(user_input)")
        db.add(f)
        db.commit()
        return repo["id"], f.id
    finally:
        db.close()


def test_explain_endpoint(monkeypatch):
    provider = Recorder()
    monkeypatch.setattr("app.agents.security_agent.build_default_manager", lambda: ProviderManager([provider]))
    repo_id, finding_id = _make_finding()
    try:
        res = client.post(f"/api/v1/findings/{finding_id}/explain")
        assert res.status_code == 200
        assert set(res.json()) == {"explanation", "severity", "confidence", "suggested_fix"}
        assert "x = eval(user_input)" in provider.prompts[0]
        assert client.post("/api/v1/findings/99999999/explain").status_code == 404
    finally:
        client.delete(f"/api/v1/repositories/{repo_id}")

import asyncio
import uuid
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from app.agents.graph import nodes
from app.agents.graph.workflow import ORDER, build_graph
from app.core.database import SessionLocal
from app.models.issue import Finding
from app.models.repository import Repository
from app.models.scan import Analysis
from app.services.repository_service import get_or_create_default_project

class Assessment(BaseModel):
    explanation: str = "ok"

class FakeAgent:
    async def analyze(self, data):
        return Assessment()

class BrokenAgent:
    async def analyze(self, data):
        raise RuntimeError("provider down")

class FakeManager:
    async def generate(self, prompt, schema, **kwargs):
        values = {"summary": "ok", "recommendations": [], "issues": [], "top_risks": []}
        data = schema(**{k: v for k, v in values.items() if k in schema.model_fields})
        return SimpleNamespace(data=data)

@pytest.fixture(autouse=True)
def fake_ai(monkeypatch):
    for name in ("security", "code-quality"):
        monkeypatch.setitem(nodes.AGENTS, name, FakeAgent)
    monkeypatch.setattr(nodes, "build_default_manager", FakeManager)

def make_analysis(status):
    with SessionLocal() as db:
        project = get_or_create_default_project(db)
        name = uuid.uuid4().hex
        repo = Repository(project_id=project.id, name=name, owner="test",
                          github_url=f"https://github.com/test/{name}")
        db.add(repo)
        db.flush()
        analysis = Analysis(repository_id=repo.id, status=status)
        db.add(analysis)
        db.flush()
        for category in ("security", "code_smell"):
            db.add(Finding(analysis_id=analysis.id, tool="ruff", rule_id="X1",
                           severity="high", category=category, file_path="app.py",
                           line_start=1, line_end=1, message="problem"))
        db.commit()
        return analysis.id

def run(analysis_id):
    return asyncio.run(build_graph().ainvoke({"analysis_id": analysis_id, "errors": []}))

def test_nodes_run_in_order():
    analysis_id = make_analysis("completed")

    async def collect():
        stream = build_graph().astream(
            {"analysis_id": analysis_id, "errors": []}, stream_mode="updates")
        return [name async for update in stream for name in update]

    assert asyncio.run(collect()) == ORDER

def test_one_failing_agent_still_reports(monkeypatch):
    monkeypatch.setitem(nodes.AGENTS, "security", BrokenAgent)
    state = run(make_analysis("completed"))
    assert state["report"]["summary"] == "ok"
    assert state["code_reviews"]
    assert any("provider down" in e for e in state["errors"])

def test_unfinished_analysis_is_rejected():
    with pytest.raises(ValueError):
        run(make_analysis("running"))
from datetime import datetime, timezone
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import Base
from app.models.user import User
from app.models.project import Project
from app.models.repository import Repository
from app.models.scan import Analysis
from app.models.issue import Finding
from app.schemas.user import UserCreate, UserResponse
from app.schemas.project import ProjectCreate, ProjectResponse
from app.schemas.repository import RepositoryCreate, RepositoryResponse
from app.schemas.analysis import AnalysisCreate, AnalysisResponse
from app.schemas.finding import FindingCreate, FindingResponse


@pytest.fixture
def db_session():
    # Use an in-memory SQLite database for isolated test execution
    engine = create_engine("sqlite:///:memory:")
    # Ensure foreign keys are enforced in SQLite for cascade tests
    from sqlalchemy import event
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


def test_create_user_and_relationships(db_session):
    # 1. Create User
    user = User(
        email="auditor@codesentinel.dev",
        password_hash="hashed_secret_123",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    assert user.id is not None
    assert user.email == "auditor@codesentinel.dev"
    assert user.password_hash == "hashed_secret_123"
    assert user.created_at is not None

    # 2. Create Project
    project = Project(
        name="CodeSentinel Core",
        owner_id=user.id,
    )
    db_session.add(project)
    db_session.commit()
    db_session.refresh(project)

    assert project.id is not None
    assert project.owner_id == user.id
    assert project.owner == user
    assert len(user.projects) == 1
    assert user.projects[0].name == "CodeSentinel Core"

    # 3. Create Repository
    repo = Repository(
        project_id=project.id,
        github_url="https://github.com/krishisinnocent/CodeSentinel",
        name="CodeSentinel",
        owner="krishisinnocent",
        branch="main",
        language="Python",
    )
    db_session.add(repo)
    db_session.commit()
    db_session.refresh(repo)

    assert repo.id is not None
    assert repo.project_id == project.id
    assert repo.project == project
    assert repo.github_url == "https://github.com/krishisinnocent/CodeSentinel"
    assert repo.name == "CodeSentinel"
    assert repo.owner == "krishisinnocent"
    assert repo.branch == "main"
    assert repo.language == "Python"
    assert repo.created_at is not None
    assert len(project.repositories) == 1

    # 4. Create Analysis
    now = datetime.now(timezone.utc)
    analysis = Analysis(
        repository_id=repo.id,
        status="running",
        started_at=now,
    )
    db_session.add(analysis)
    db_session.commit()
    db_session.refresh(analysis)

    assert analysis.id is not None
    assert analysis.repository_id == repo.id
    assert analysis.status == "running"
    assert analysis.started_at is not None
    assert analysis.completed_at is None
    assert len(repo.analyses) == 1

    # 5. Create Findings
    finding_1 = Finding(
        analysis_id=analysis.id,
        tool="semgrep",
        rule_id="python.lang.security.deserialization.pickle",
        severity="high",
        file_path="backend/app/services/parser.py",
        line_start=15,
        line_end=18,
        message="Avoid unpickling untrusted data",
    )
    finding_2 = Finding(
        analysis_id=analysis.id,
        tool="bandit",
        rule_id="B301",
        severity="medium",
        file_path="backend/app/main.py",
        line_start=50,
        line_end=50,
        message="Standard pseudo-random generators not suitable for security",
    )
    db_session.add_all([finding_1, finding_2])
    db_session.commit()
    db_session.refresh(analysis)

    assert len(analysis.findings) == 2
    assert finding_1.analysis == analysis
    assert finding_2.analysis == analysis
    assert finding_1.tool == "semgrep"
    assert finding_2.tool == "bandit"


def test_cascade_delete_project(db_session):
    user = User(email="test@user.com", password_hash="hash")
    db_session.add(user)
    db_session.commit()

    project = Project(name="Project to Delete", owner_id=user.id)
    db_session.add(project)
    db_session.commit()

    repo = Repository(
        project_id=project.id,
        github_url="https://github.com/test/repo",
        name="repo",
        owner="test",
        branch="main",
        language="Python",
    )
    db_session.add(repo)
    db_session.commit()

    analysis = Analysis(repository_id=repo.id, status="completed")
    db_session.add(analysis)
    db_session.commit()

    finding = Finding(
        analysis_id=analysis.id,
        tool="ruff",
        rule_id="F401",
        severity="low",
        file_path="main.py",
        line_start=1,
        line_end=1,
        message="Import unused",
    )
    db_session.add(finding)
    db_session.commit()

    # Now delete the project - should cascade through repositories, analyses, and findings
    db_session.delete(project)
    db_session.commit()

    assert db_session.query(Repository).filter_by(id=repo.id).first() is None
    assert db_session.query(Analysis).filter_by(id=analysis.id).first() is None
    assert db_session.query(Finding).filter_by(id=finding.id).first() is None
    # User still exists
    assert db_session.query(User).filter_by(id=user.id).first() is not None


def test_schemas_validation():
    # User schema
    user_in = UserCreate(email="test@example.com", password="secretpassword")
    assert user_in.email == "test@example.com"
    assert user_in.password == "secretpassword"

    # Project schema
    proj_in = ProjectCreate(name="CodeSentinel", owner_id=1)
    assert proj_in.name == "CodeSentinel"
    assert proj_in.owner_id == 1

    # Repository schema
    repo_in = RepositoryCreate(
        project_id=1,
        github_url="https://github.com/krishisinnocent/CodeSentinel",
        name="CodeSentinel",
        owner="krishisinnocent",
        branch="main",
        language="Python",
    )
    assert repo_in.name == "CodeSentinel"
    assert repo_in.owner == "krishisinnocent"
    assert repo_in.github_url == "https://github.com/krishisinnocent/CodeSentinel"
    assert repo_in.branch == "main"
    assert repo_in.language == "Python"

    repo_res = RepositoryResponse(
        id=1,
        project_id=1,
        github_url="https://github.com/krishisinnocent/CodeSentinel",
        name="CodeSentinel",
        owner="krishisinnocent",
        branch="main",
        language="Python",
        created_at=datetime.now(timezone.utc),
    )
    assert repo_res.id == 1
    assert repo_res.created_at is not None

    # Analysis schema
    analysis_in = AnalysisCreate(repository_id=1, status="pending")
    assert analysis_in.status == "pending"

    # Finding schema
    finding_in = FindingCreate(
        analysis_id=1,
        tool="semgrep",
        rule_id="rule.id.123",
        severity="critical",
        file_path="app/sec.py",
        line_start=10,
        line_end=12,
        message="SQL injection vulnerability detected",
    )
    assert finding_in.severity == "critical"

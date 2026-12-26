import asyncio
import json


from app.agents.graph.workflow import build_graph
from app.core.database import SessionLocal
from app.models.ai_review import AIReview

from app.celery_app import celery_app
from app.services.github_service import get_repository_info
from app.services.pipeline import run_analysis_pipeline


@celery_app.task(bind=True, name="app.workers.audit_tasks.run_analysis", max_retries=2)
def run_analysis(self, analysis_id: int) -> dict:
    from app.core.database import SessionLocal
    from app.models.scan import Analysis
    from app.services.repository_service import CloneError
    from sqlalchemy.exc import OperationalError
    try:
        return run_analysis_pipeline(analysis_id)
    except (CloneError, OperationalError) as exc:
        transient = isinstance(exc, OperationalError) or any(x in str(exc).lower() for x in ('timed out','connection','resolve host','502','503','504'))
        if transient and self.request.retries < self.max_retries:
            with SessionLocal() as db:
                row = db.get(Analysis, analysis_id)
                if not row or row.status == 'cancelled': return {'status':'cancelled'}
                row.status='queued'; row.completed_at=None; db.commit()
            raise self.retry(exc=exc, countdown=10 * 2 ** self.request.retries)
        raise


# NOTE: superseded by run_analysis above (POST /audits no longer uses it); kept for reference.


@celery_app.task(
    bind=True,
    name="app.workers.audit_tasks.run_repository_audit",
    max_retries=2,
    default_retry_delay=10,
)
def run_repository_audit(self, repo_url: str) -> dict:
    try:
        # Step 1: Fetch repository metadata
        repository = get_repository_info(repo_url)

        # Step 2: Placeholder for your analyzer pipeline
        # TODO: Inspect repository files
        # TODO: Run code quality checks
        # TODO: Run security and vulnerability checks
        # TODO: Store findings in PostgreSQL
        # TODO: Generate the final audit report

        return {
            "status": "completed",
            "repository": repository,
            "findings": [],
            "message": (
                "Repository fetched successfully. "
                "Analysis modules are not implemented yet."
            ),
        }

    except Exception as exc:
        # Retry only transient/network failures.
        # Do not retry invalid URLs or inaccessible repositories.
        from httpx import (
            TimeoutException,
            NetworkError,
            HTTPStatusError,
        )

        if isinstance(exc, (TimeoutException, NetworkError)):
            raise self.retry(exc=exc)

        if isinstance(exc, HTTPStatusError):
            if exc.response.status_code >= 500:
                raise self.retry(exc=exc)

        raise

# NEW AI REVIEW CODE
PARTS = [
    "code_reviews",
    "security_reviews",
    "architecture_review",
    "testing_review",
]

def _finish_review(review_id, status, report=None, error=None):
    with SessionLocal() as db:
        review = db.get(AIReview, review_id)
        if review is None:          # analysis was deleted meanwhile
            return
        review.status = status
        review.report_json = json.dumps(report) if report else None
        review.error = error[:2000] if error else None
        db.commit()

@celery_app.task(name="run_ai_review")
def run_ai_review(review_id: int):
    with SessionLocal() as db:
        review = db.get(AIReview, review_id)
        if review is None or review.status not in ("queued", "running"):
            return
        review.status = "running"
        analysis_id = review.analysis_id
        db.commit()

    try:
        state = asyncio.run(build_graph().ainvoke(
            {"analysis_id": analysis_id, "errors": []}))
    except Exception as exc:
        _finish_review(review_id, "failed", error=str(exc))
        raise

    report = {key: state.get(key) for key in [*PARTS, "report"]}
    status = "completed" if any(state.get(k) for k in PARTS) else "failed"
    _finish_review(review_id, status, report, "\n".join(state.get("errors", [])))

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, HttpUrl
from celery.result import AsyncResult
from sqlalchemy.orm import Session

from app.celery_app import celery_app
from app.core.database import get_db
from app.services.analysis_service import AnalysisService, QueueUnavailable
from app.services.repository_service import InvalidRepositoryURL, RepositoryNotFound

router = APIRouter(prefix="/audits", tags=["Audits"])


class AuditRequest(BaseModel):
    repo_url: HttpUrl


@router.post("", status_code=202)
def create_audit(request: AuditRequest, db: Session = Depends(get_db)):
    """Paste a GitHub URL: registers the repository, creates an Analysis, queues the job and returns
    immediately. The clone + analysis happen in a Celery worker; poll GET /analyses/{analysis_id}
    for status and GET /analyses/{analysis_id}/findings for the results."""
    repo_url = str(request.repo_url).rstrip("/")

    try:
        repo, analysis, task_id = AnalysisService.start_audit(db, repo_url)
    except InvalidRepositoryURL as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RepositoryNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except QueueUnavailable:
        raise HTTPException(status_code=503, detail="Job queue is unavailable. Is Redis running?")

    return {
        "task_id": task_id,
        "analysis_id": analysis.id,
        "repository_id": repo.id,
        "status": "queued",
        "message": "Repository audit has been queued.",
    }


@router.get("/{task_id}")
def get_audit_status(task_id: str):
    if not task_id or len(task_id) > 100:
        raise HTTPException(
            status_code=400,
            detail="Invalid task ID",
        )

    result = AsyncResult(task_id, app=celery_app)

    if result.state == "PENDING":
        status = "queued"
    elif result.state == "STARTED":
        status = "running"
    elif result.state == "SUCCESS":
        status = "completed"
    elif result.state == "FAILURE":
        status = "failed"
    else:
        status = result.state.lower()

    response = {
        "task_id": task_id,
        "status": status,
    }

    if result.state == "SUCCESS":
        response["result"] = result.result
    elif result.state == "FAILURE":
        response["error"] = "Audit failed. Check worker logs."

    return response

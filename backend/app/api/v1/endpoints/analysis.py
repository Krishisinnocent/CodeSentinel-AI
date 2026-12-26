import json

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.scan import Analysis
from app.models.ai_review import AIReview
from app.models.issue import Finding
from app.models.repository import Repository
from app.schemas.analysis import AnalysisCreate, AnalysisResponse
from app.schemas.finding import FindingResponse
from app.services.finding_service import FindingService

router = APIRouter()

# -------------------------------------------------------------------------
# AI REVIEW: Helper functions
# -------------------------------------------------------------------------

def _latest_review(db, analysis_id):
    return (
        db.query(AIReview)
        .filter(AIReview.analysis_id == analysis_id)
        .order_by(AIReview.id.desc())
        .first()
    )


def _review_out(review):
    return {
        "id": review.id,
        "analysis_id": review.analysis_id,
        "status": review.status,
        "error": review.error,
        "result": (
            json.loads(review.report_json)
            if review.report_json
            else None
        ),
    }


# -------------------------------------------------------------------------
# CREATE: Create/queue a new analysis job
# -------------------------------------------------------------------------
@router.post(
    "/analyses",
    response_model=AnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create analysis",
    description="Creates and queues a new analysis job for a repository.",
)
@router.post(
    "/analysis",
    response_model=AnalysisResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def create_analysis(
    analysis_in: AnalysisCreate,
    db: Session = Depends(get_db),
) -> Analysis:
    # Verify the referenced repository exists
    repo = db.query(Repository).filter(Repository.id == analysis_in.repository_id).first()
    if not repo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Repository with ID {analysis_in.repository_id} not found.",
        )

    from app.services.analysis_service import AnalysisService, QueueUnavailable
    analysis = AnalysisService.create_analysis(db, repo.id)
    try:
        AnalysisService.queue_analysis(db, analysis)
    except QueueUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc
    db.refresh(analysis)
    return analysis


# -------------------------------------------------------------------------
# READ: Get a single analysis by ID
# -------------------------------------------------------------------------
@router.get(
    "/analyses/{id}",
    response_model=AnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Get analysis by ID",
    description="Returns analysis job details for a specific analysis ID.",
)
@router.get(
    "/analysis/{id}",
    response_model=AnalysisResponse,
    status_code=status.HTTP_200_OK,
    include_in_schema=False,
)
def get_analysis_by_id(
    id: int,
    db: Session = Depends(get_db),
) -> Analysis:
    analysis = db.query(Analysis).filter(Analysis.id == id).first()
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {id} not found.",
        )
    return analysis


# -------------------------------------------------------------------------
# READ: List all analyses with optional filtering and pagination
# -------------------------------------------------------------------------
@router.get(
    "/analyses",
    response_model=List[AnalysisResponse],
    status_code=status.HTTP_200_OK,
    summary="List analyses",
    description="Retrieves a list of analysis jobs with optional filtering by repository or status.",
)
def get_analyses(
    repository_id: Optional[int] = Query(None, description="Filter analyses by repository ID"),
    status: Optional[str] = Query(None, description="Filter analyses by job status"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=100, description="Maximum number of records to return"),
    db: Session = Depends(get_db),
) -> List[Analysis]:
    query = db.query(Analysis)
    if repository_id is not None:
        query = query.filter(Analysis.repository_id == repository_id)
    if status is not None:
        query = query.filter(Analysis.status == status)
    return query.offset(skip).limit(limit).all()


# -------------------------------------------------------------------------
# READ: List findings for one analysis
# -------------------------------------------------------------------------
@router.get(
    "/analyses/{id}/findings",
    response_model=List[FindingResponse],
    status_code=status.HTTP_200_OK,
    summary="List findings of an analysis",
    description="Returns the findings detected by a specific analysis, optionally filtered by severity.",
)
def get_analysis_findings(
    id: int,
    severity: Optional[str] = Query(None, description="Filter by severity (critical, high, medium, low, info)"),
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(500, ge=1, le=500, description="Maximum number of records to return"),
    db: Session = Depends(get_db),
) -> List[Finding]:
    if not db.query(Analysis.id).filter(Analysis.id == id).first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {id} not found.",
        )
    query = db.query(Finding).filter(Finding.analysis_id == id)
    if severity is not None:
        query = query.filter(Finding.severity == severity.lower())
    if category: query = query.filter(Finding.category == category)
    if search:
        from sqlalchemy import or_
        query = query.filter(or_(*(col.icontains(search, autoescape=True) for col in (Finding.message, Finding.file_path, Finding.rule_id, Finding.category))))
    return query.order_by(Finding.id).offset(skip).limit(limit).all()


# -------------------------------------------------------------------------
# READ: Finding counts for one analysis
# -------------------------------------------------------------------------
@router.get(
    "/analyses/{id}/summary",
    status_code=status.HTTP_200_OK,
    summary="Summary of an analysis",
    description="Status, score and finding counts by severity, tool and category.",
)
def get_analysis_summary(id: int, db: Session = Depends(get_db)) -> dict:
    analysis = db.query(Analysis).filter(Analysis.id == id).first()
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {id} not found.",
        )
    return {
        "analysis_id": analysis.id,
        "repository_id": analysis.repository_id,
        "status": analysis.status,
        "score": analysis.score,
        "error_message": analysis.error_message,
        **FindingService.summary(db, id),
    }


# -------------------------------------------------------------------------
# DELETE: Delete an analysis by ID
# -------------------------------------------------------------------------
@router.delete(
    "/analyses/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete analysis",
    description="Deletes an analysis job by its ID.",
)
@router.delete(
    "/analysis/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    include_in_schema=False,
)
def delete_analysis(
    id: int,
    db: Session = Depends(get_db),
) -> Response:
    analysis = db.query(Analysis).filter(Analysis.id == id).first()
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Analysis with ID {id} not found.",
        )
    db.delete(analysis)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/analyses/{id}/structure")
def get_structure(id: int, db: Session = Depends(get_db)):
    import json
    analysis = db.get(Analysis, id)
    if not analysis: raise HTTPException(404, "Analysis not found")
    return json.loads(analysis.metadata_json or "{}")

@router.post("/analyses/{id}/cancel")
def cancel_analysis(id: int, db: Session = Depends(get_db)):
    from app.services.analysis_service import _now
    count = db.query(Analysis).filter(Analysis.id == id, Analysis.status.in_(["pending", "queued", "running"])).update({"status":"cancelled", "completed_at":_now()}, synchronize_session=False)
    db.commit()
    if not count: raise HTTPException(409, "Analysis is not active")
    return {"status":"cancelled"}

# -------------------------------------------------------------------------
# AI REVIEW: Start a new review
# -------------------------------------------------------------------------

@router.post("/analyses/{analysis_id}/review", status_code=202)
def start_review(
    analysis_id: int,
    db: Session = Depends(get_db)
):
    from app.workers.audit_tasks import run_ai_review

    analysis = db.get(Analysis, analysis_id)

    if analysis is None:
        raise HTTPException(404, "Analysis not found")

    if analysis.status != "completed":
        raise HTTPException(409, "Analysis is not completed")

    latest = _latest_review(db, analysis_id)

    if latest and latest.status in ("queued", "running"):
        raise HTTPException(
            409,
            "A review is already in progress"
        )

    review = AIReview(
        analysis_id=analysis_id,
        status="queued"
    )

    db.add(review)
    db.commit()
    db.refresh(review)

    try:
        run_ai_review.delay(review.id)

    except Exception:
        review.status = "failed"
        review.error = "Queue unavailable"
        db.commit()

        raise HTTPException(
            503,
            "Queue unavailable"
        )

    return _review_out(review)


# -------------------------------------------------------------------------
# AI REVIEW: Get the latest review
# -------------------------------------------------------------------------

@router.get("/analyses/{analysis_id}/review")
def get_review(
    analysis_id: int,
    db: Session = Depends(get_db)
):
    review = _latest_review(db, analysis_id)

    if review is None:
        raise HTTPException(404, "No review yet")

    return _review_out(review)
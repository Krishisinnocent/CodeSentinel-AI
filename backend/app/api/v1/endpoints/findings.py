import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.security_agent import AgentInput, SecurityAgent, SecurityAssessment
from app.core.database import get_db
from app.models.issue import Finding
from app.schemas.finding import FindingResponse
from app.services.ai.base import AllProvidersFailedError
from app.services.finding_service import FindingService

log = logging.getLogger("codesentinel.findings")

router = APIRouter()


# -------------------------------------------------------------------------
# READ: List findings across analyses
# -------------------------------------------------------------------------
@router.get(
    "/findings",
    response_model=List[FindingResponse],
    status_code=status.HTTP_200_OK,
    summary="List findings",
    description="Retrieves findings across all analyses, optionally filtered by analysis, severity or tool.",
)
def get_findings(
    analysis_id: Optional[int] = Query(None, description="Filter by analysis ID"),
    severity: Optional[str] = Query(None, description="Filter by severity (critical, high, medium, low, info)"),
    tool: Optional[str] = Query(None, description="Filter by analyzer tool"),
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(500, ge=1, le=500, description="Maximum number of records to return"),
    db: Session = Depends(get_db),
) -> List[Finding]:
    query = db.query(Finding)
    if analysis_id is not None:
        query = query.filter(Finding.analysis_id == analysis_id)
    if severity is not None:
        query = query.filter(Finding.severity == severity.lower())
    if tool is not None:
        query = query.filter(Finding.tool == tool)
    if category: query = query.filter(Finding.category == category)
    if search:
        from sqlalchemy import or_
        query = query.filter(or_(*(col.icontains(search, autoescape=True) for col in (Finding.message, Finding.file_path, Finding.rule_id, Finding.category))))
    return query.order_by(Finding.id).offset(skip).limit(limit).all()


# -------------------------------------------------------------------------
# AI: Security Agent V1 explains one finding
# -------------------------------------------------------------------------
@router.post(
    "/findings/{finding_id}/explain",
    response_model=SecurityAssessment,
    status_code=status.HTTP_200_OK,
    summary="Explain a finding with the Security Agent",
    description=(
        "Sends ONLY this finding and its short code snippet (never the repository) to the configured "
        "AI provider and returns an explanation, severity, confidence and a suggested fix."
    ),
)
def explain_finding(finding_id: int, db: Session = Depends(get_db)) -> SecurityAssessment:
    finding = FindingService.get(db, finding_id)
    if not finding:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Finding with ID {finding_id} not found.")
    item = AgentInput.from_finding(finding)
    db.close()  # don't hold a DB connection while waiting on the LLM
    try:
        result = SecurityAgent().analyze_sync(item)  # sync endpoint -> runs in a worker thread
    except AllProvidersFailedError as exc:
        log.warning("security agent failed for finding %s: %s", finding_id, exc)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="No AI provider could answer. Check API keys / Ollama.")
    return result.data

@router.post('/findings/{finding_id}/agents/{agent}', response_model=SecurityAssessment)
def specialist_review(finding_id: int, agent: str, db: Session = Depends(get_db)):
    from app.agents.specialists import AGENTS
    item = FindingService.get(db, finding_id)
    if not item or agent not in AGENTS: raise HTTPException(404, 'Finding or agent not found')
    context = AgentInput.from_finding(item)
    db.close()
    try: return AGENTS[agent]().analyze_sync(context).data
    except AllProvidersFailedError: raise HTTPException(502, 'No AI provider available')

@router.get('/findings/{finding_id}', response_model=FindingResponse)
def finding_detail(finding_id: int, db: Session = Depends(get_db)):
    item = FindingService.get(db, finding_id)
    if not item: raise HTTPException(404, 'Finding not found')
    return item

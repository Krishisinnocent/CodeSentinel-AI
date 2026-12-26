"""AnalysisService: the life cycle of one analysis run.

    create_analysis()  ->  queue_analysis()  ->  [Celery worker]  ->  save_results()
         pending              queued              running              completed / failed
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.analyzers.base import CommonFinding
from app.analyzers.normalizer import compute_score
from app.models.repository import Repository
from app.models.scan import Analysis
from app.services.finding_service import FindingService
from app.services.repository_service import RepositoryService

log = logging.getLogger("codesentinel.analysis")


class AnalysisNotFound(LookupError):
    pass


class QueueUnavailable(RuntimeError):
    """The broker (Redis) could not be reached."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


class AnalysisService:
    # ------------------------------------------------------------------ API side
    @staticmethod
    def create_analysis(db: Session, repository_id: int) -> Analysis:
        if not db.query(Repository.id).filter(Repository.id == repository_id).first():
            raise LookupError(f"Repository with ID {repository_id} not found.")
        analysis = Analysis(repository_id=repository_id, status="pending")
        db.add(analysis)
        db.commit()
        db.refresh(analysis)
        return analysis

    @staticmethod
    def queue_analysis(db: Session, analysis: Analysis) -> str:
        """Hand the analysis to Celery and return immediately with the task id."""
        from app.workers.audit_tasks import run_analysis  # local import: avoids a circular import

        # Mark "queued" BEFORE publishing: a fast worker may flip it to "running" immediately,
        # and we must not overwrite that afterwards.
        analysis.status = "queued"
        db.commit()
        try:
            task = run_analysis.delay(analysis.id)
        except Exception as exc:  # kombu OperationalError etc. when Redis is down
            AnalysisService.mark_failed(db, analysis.id, f"Could not queue analysis: {exc}")
            raise QueueUnavailable(str(exc)) from exc
        return task.id

    @staticmethod
    def start_audit(db: Session, github_url: str) -> tuple[Repository, Analysis, str]:
        """GitHub URL -> repository row -> analysis row -> queued job."""
        repo = RepositoryService.get_or_create_from_url(db, github_url)
        analysis = AnalysisService.create_analysis(db, repo.id)
        task_id = AnalysisService.queue_analysis(db, analysis)
        return repo, analysis, task_id

    # ------------------------------------------------------------------ worker side
    @staticmethod
    def mark_running(db: Session, analysis_id: int) -> Analysis:
        analysis = AnalysisService._get(db, analysis_id)
        if analysis.status in ("cancelled", "completed"):
            return analysis
        analysis.status = "running"
        analysis.started_at = _now()
        analysis.completed_at = None
        analysis.error_message = None
        db.commit()
        return analysis

    @staticmethod
    def save_results(db: Session, analysis_id: int, findings: list[CommonFinding], warnings: str | None = None, metadata: dict | None = None) -> Analysis:
        """Store findings + final status + score in ONE transaction (all or nothing).
        Replaces any earlier findings, so a re-run of the same analysis never duplicates rows."""
        analysis = AnalysisService._get(db, analysis_id)
        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).with_for_update().populate_existing().one()
        if analysis.status == "cancelled":
            return analysis
        import json
        analysis.metadata_json = json.dumps(metadata or {})
        try:
            FindingService.delete_for_analysis(db, analysis_id)
            FindingService.bulk_create(db, analysis_id, findings)
            analysis.status = "completed"
            analysis.completed_at = _now()
            analysis.score = compute_score(findings)
            analysis.error_message = warnings  # e.g. "ruff: error ..." - partial results are still saved
            db.commit()
        except Exception:
            db.rollback()
            raise
        db.refresh(analysis)
        return analysis

    @staticmethod
    def mark_failed(db: Session, analysis_id: int, error: str) -> None:
        db.rollback()
        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        if analysis is None or analysis.status == "cancelled":
            return
        analysis.status = "failed"
        analysis.completed_at = _now()
        analysis.error_message = error[:2000]
        db.commit()

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _get(db: Session, analysis_id: int) -> Analysis:
        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        if analysis is None:
            raise AnalysisNotFound(f"Analysis with ID {analysis_id} not found.")
        return analysis

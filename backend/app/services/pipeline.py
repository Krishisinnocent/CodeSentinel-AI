"""The worker-side pipeline: clone -> analyze -> save. Called by the Celery task."""
from __future__ import annotations

import logging
from pathlib import Path

from app.analyzers import run_analyzers
from app.analyzers.base import Analyzer
from app.core.database import SessionLocal
from app.models.scan import Analysis
from app.services.analysis_service import AnalysisService
from app.services.repository_service import RepositoryService

log = logging.getLogger("codesentinel.pipeline")


def run_analysis_pipeline(
    analysis_id: int,
    local_path: Path | None = None,
    analyzers: list[Analyzer] | None = None,
) -> dict:
    """Run one analysis end to end and record the outcome in the database.

    `local_path` skips the clone and analyzes an existing directory (used by tests / local runs).
    Any exception marks the analysis "failed" with the reason, then is re-raised so Celery sees it.
    """
    db = SessionLocal()
    try:
        state = AnalysisService.mark_running(db, analysis_id)
        if state.status in ("cancelled", "completed"):
            return {"analysis_id": analysis_id, "status": state.status}
        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).one()
        repo = analysis.repository

        if local_path is not None:
            result = run_analyzers(local_path, analyzers)
        else:
            with RepositoryService.cloned(repo) as path:
                result = run_analyzers(path, analyzers)

        if result.all_failed:
            raise RuntimeError("All analyzers failed: " + "; ".join(f"{k}: {v}" for k, v in result.tool_status.items()))

        failed = {k: v for k, v in result.tool_status.items() if v.startswith("error")}
        warnings = "; ".join(f"{k} {v}" for k, v in failed.items()) or None
        saved = AnalysisService.save_results(db, analysis_id, result.findings, warnings, {**result.metadata, "tools": result.tool_status})
        log.info("analysis %s completed: %d findings, score %s", analysis_id, len(result.findings), saved.score)
        return {
            "analysis_id": analysis_id,
            "status": saved.status,
            "score": saved.score,
            "findings": len(result.findings),
            "tools": result.tool_status,
        }
    except Exception as exc:
        log.exception("analysis %s failed", analysis_id)
        AnalysisService.mark_failed(db, analysis_id, f"{type(exc).__name__}: {exc}")
        raise
    finally:
        db.close()

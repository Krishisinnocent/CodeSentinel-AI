"""FindingService: persist and query normalized findings."""
from __future__ import annotations

from collections import Counter
from typing import Iterable

from sqlalchemy.orm import Session

from app.analyzers.base import CommonFinding
from app.models.issue import Finding


def _clean(text: str | None) -> str | None:
    """PostgreSQL text columns reject NUL (0x00); some repos contain binary-ish test fixtures."""
    return text.replace("\x00", "") if text else text


class FindingService:
    @staticmethod
    def bulk_create(db: Session, analysis_id: int, findings: Iterable[CommonFinding]) -> int:
        """Add rows to the session (caller commits, so saving results stays one transaction)."""
        rows = [
            Finding(
                analysis_id=analysis_id,
                tool=f.tool, rule_id=_clean(f.rule_id), severity=f.severity, category=f.category,
                file_path=_clean(f.file_path), line_start=f.line_start, line_end=f.line_end,
                message=_clean(f.message), code_snippet=_clean(f.code_snippet),
            )
            for f in findings
        ]
        db.add_all(rows)
        return len(rows)

    @staticmethod
    def delete_for_analysis(db: Session, analysis_id: int) -> None:
        db.query(Finding).filter(Finding.analysis_id == analysis_id).delete(synchronize_session=False)

    @staticmethod
    def get(db: Session, finding_id: int) -> Finding | None:
        return db.query(Finding).filter(Finding.id == finding_id).first()

    @staticmethod
    def summary(db: Session, analysis_id: int) -> dict:
        rows = db.query(Finding.severity, Finding.tool, Finding.category).filter(Finding.analysis_id == analysis_id).all()
        return {
            "total": len(rows),
            "by_severity": dict(Counter(r.severity for r in rows)),
            "by_tool": dict(Counter(r.tool for r in rows)),
            "by_category": dict(Counter(r.category or "uncategorized" for r in rows)),
        }

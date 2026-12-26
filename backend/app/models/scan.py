from datetime import datetime
from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base

if TYPE_CHECKING:
    from app.models.repository import Repository
    from app.models.issue import Finding


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    repository_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False, index=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # overall 0-100, set when analysis completes
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # set when status == "failed"

    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Relationships
    repository: Mapped["Repository"] = relationship("Repository", back_populates="analyses")
    findings: Mapped[List["Finding"]] = relationship(
        "Finding",
        back_populates="analysis",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Analysis(id={self.id}, repository_id={self.repository_id}, status='{self.status}')>"

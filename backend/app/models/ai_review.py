from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import backref, relationship

from app.core.database import Base

class AIReview(Base):
    __tablename__ = "ai_reviews"

    id = Column(Integer, primary_key=True)
    analysis_id = Column(Integer, ForeignKey("analyses.id", ondelete="CASCADE"),
                         nullable=False, index=True)
    status = Column(String(20), nullable=False, default="queued")
    report_json = Column(Text)
    error = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    analysis = relationship(
        "Analysis", backref=backref("ai_reviews", cascade="all, delete-orphan"))
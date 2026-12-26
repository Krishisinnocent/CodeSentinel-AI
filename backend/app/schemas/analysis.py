from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class AnalysisBase(BaseModel):
    status: str = Field("pending", max_length=50, description="Analysis job status", examples=["pending", "running", "completed", "failed"])
    started_at: Optional[datetime] = Field(None, description="Analysis start timestamp")
    completed_at: Optional[datetime] = Field(None, description="Analysis completion timestamp")
    score: Optional[int] = Field(None, ge=0, le=100, description="Overall health score (0-100), set once the analysis completes", examples=[84])


class AnalysisCreate(AnalysisBase):
    repository_id: int = Field(..., description="Repository ID under analysis", examples=[1])


class AnalysisResponse(AnalysisBase):
    id: int = Field(..., description="Analysis unique ID", examples=[1])
    repository_id: int = Field(..., description="Repository ID", examples=[1])
    error_message: Optional[str] = Field(None, description="Why the analysis failed (only set when status is 'failed')")

    model_config = ConfigDict(from_attributes=True)

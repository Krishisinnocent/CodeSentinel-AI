from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Project name", examples=["CodeSentinel"])


class ProjectCreate(ProjectBase):
    owner_id: int = Field(..., description="ID of project owner", examples=[1])


class ProjectResponse(ProjectBase):
    id: int = Field(..., description="Project unique ID", examples=[1])
    owner_id: int = Field(..., description="Owner user ID", examples=[1])
    created_at: datetime = Field(..., description="Timestamp when project was created")

    model_config = ConfigDict(from_attributes=True)

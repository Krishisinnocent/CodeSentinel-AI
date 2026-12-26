from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class RepositoryBase(BaseModel):
    github_url: str = Field(..., max_length=500, description="GitHub repository URL", examples=["https://github.com/krishisinnocent/CodeSentinel"])
    name: str = Field(..., min_length=1, max_length=255, description="Repository name", examples=["CodeSentinel"])
    owner: str = Field(..., min_length=1, max_length=100, description="Repository owner or organization", examples=["krishisinnocent"])
    branch: str = Field("main", max_length=100, description="Target or default git branch", examples=["main"])
    language: Optional[str] = Field(None, max_length=50, description="Primary detected programming language", examples=["Python"])


class RepositoryCreate(RepositoryBase):
    project_id: Optional[int] = Field(None, description="Associated Project ID (optional, defaults to default project)", examples=[1])


class RepositoryResponse(RepositoryBase):
    id: int = Field(..., description="Repository unique ID", examples=[1])
    project_id: int = Field(..., description="Associated Project ID", examples=[1])
    created_at: datetime = Field(..., description="Repository creation timestamp")

    model_config = ConfigDict(from_attributes=True)

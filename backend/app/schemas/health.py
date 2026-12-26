from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field(..., description="Status of the application service", examples=["ok"])

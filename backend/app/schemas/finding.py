from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class FindingBase(BaseModel):
    tool: str = Field(..., max_length=50, description="Tool name (e.g. semgrep, bandit, ruff, eslint)", examples=["semgrep"])
    rule_id: str = Field(..., max_length=150, description="Analyzer rule ID", examples=["python.lang.security.audit.exec-detected"])
    severity: str = Field(..., max_length=20, description="Issue severity (critical, high, medium, low, info)", examples=["high"])
    file_path: str = Field(..., max_length=500, description="Path to file where finding is located", examples=["backend/app/main.py"])
    line_start: Optional[int] = Field(None, ge=1, description="Starting line number", examples=[42])
    line_end: Optional[int] = Field(None, ge=1, description="Ending line number", examples=[45])
    message: str = Field(..., description="Description or explanation of finding", examples=["Use of exec detected"])
    category: Optional[str] = Field(None, max_length=50, description="Normalized category (sql_injection, hardcoded_secret, dangerous_function, weak_crypto, insecure_config, unused_import, code_smell, ...)", examples=["dangerous_function"])
    code_snippet: Optional[str] = Field(None, description="A few lines of code around the finding", examples=["eval(user_input)"])


class FindingCreate(FindingBase):
    analysis_id: int = Field(..., description="Associated Analysis ID", examples=[1])


class FindingResponse(FindingBase):
    id: int = Field(..., description="Finding unique ID", examples=[1])
    analysis_id: int = Field(..., description="Analysis ID", examples=[1])
    created_at: datetime = Field(..., description="Timestamp when finding was created")

    model_config = ConfigDict(from_attributes=True)

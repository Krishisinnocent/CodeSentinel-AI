from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "CodeSentinel"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"

    # CORS configuration
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # Repository cloning / analysis
    CLONE_BASE_DIR: str = ""  # empty -> <system temp>/codesentinel-clones
    CLONE_TIMEOUT_SECONDS: int = 300
    MAX_REPO_SIZE_MB: int = 500
    ANALYZER_TIMEOUT_SECONDS: int = 600  # per analyzer
    SEMGREP_CONFIG: str = ""  # empty -> bundled rules; or e.g. "p/security-audit" (needs internet)

    # Database configuration
    # Can be SQLite for development/testing or PostgreSQL (e.g. postgresql+psycopg2://user:password@localhost:5432/dbname)
    DATABASE_URL: str = "sqlite:///./codesentinel.db"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def assemble_db_connection(cls, v: Union[str, None]) -> str:
        if isinstance(v, str) and v.strip():
            # SQLAlchemy 2.0 requires postgresql:// instead of legacy postgres://
            if v.startswith("postgres://"):
                return v.replace("postgres://", "postgresql+psycopg2://", 1)
            elif v.startswith("postgresql://") and not v.startswith("postgresql+"):
                return v.replace("postgresql://", "postgresql+psycopg2://", 1)
            return v
        return "sqlite:///./codesentinel.db"

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, list):
            return v
        return []

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


settings = Settings()

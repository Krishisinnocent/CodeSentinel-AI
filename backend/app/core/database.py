from typing import Generator
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, Session, DeclarativeBase
from app.core.config import settings

class Base(DeclarativeBase):
    pass


# Configure connection arguments based on database dialect
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def init_db() -> None:
    """Initialize database tables according to defined models.

    The API and the Celery worker both call this at startup. On a fresh PostgreSQL database two
    concurrent create_all() calls race ("duplicate key ... pg_type"), so serialize them with an
    advisory lock that is released when the transaction ends."""
    from app.models.ai_review import AIReview  # noqa: F401

    with engine.begin() as conn:
        if conn.dialect.name == "postgresql":
            conn.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": 7_243_001})
        Base.metadata.create_all(bind=conn)
        _add_missing_columns(conn)


# Columns added after the first release. create_all never alters existing tables,
# so until Alembic is set up we add these by hand (works on SQLite and PostgreSQL).
_ADDED_COLUMNS: dict[str, dict[str, str]] = {
    "analyses": {"metadata_json": "TEXT", "score": "INTEGER", "error_message": "TEXT"},
    "findings": {"category": "VARCHAR(50)", "code_snippet": "TEXT"},
}


def _add_missing_columns(conn) -> None:
    insp = inspect(conn)
    tables = set(insp.get_table_names())
    for table, columns in _ADDED_COLUMNS.items():
        if table not in tables:
            continue
        existing = {c["name"] for c in insp.get_columns(table)}
        for name, ddl_type in columns.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl_type}"))


def get_db() -> Generator[Session, None, None]:
    """Dependency for providing a SQLAlchemy database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

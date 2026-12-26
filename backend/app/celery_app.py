import os

from celery import Celery
from celery.signals import worker_init
from dotenv import load_dotenv

load_dotenv()

celery_app = Celery(
    "codesentinel",
    broker=os.getenv(
        "CELERY_BROKER_URL",
        "redis://localhost:6379/0",
    ),
    backend=os.getenv(
        "CELERY_RESULT_BACKEND",
        "redis://localhost:6379/1",
    ),
    include=["app.workers.audit_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    result_expires=3600,
    timeZone="Asia/Kolkata",
    enable_utc=True,
    # Analyses are long-running: take one job at a time and only acknowledge it once it has finished,
    # so a job is redelivered if the worker dies mid-run.
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    task_soft_time_limit=int(os.getenv("ANALYSIS_SOFT_TIME_LIMIT", "900")),
    task_time_limit=int(os.getenv("ANALYSIS_HARD_TIME_LIMIT", "1000")),
)


@worker_init.connect
def _prepare_database(**_kwargs) -> None:
    """Make sure tables exist even if the worker starts before the API does."""
    from app.core.database import init_db

    init_db()
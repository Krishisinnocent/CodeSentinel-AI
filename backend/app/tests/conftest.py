import pytest

from app.core.database import init_db


@pytest.fixture(scope="session", autouse=True)
def _prepare_database():
    """TestClient(app) without a `with` block skips the startup hook, so create
    tables and add any missing columns exactly like the app does on startup."""
    init_db()

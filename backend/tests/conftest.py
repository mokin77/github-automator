import os
import sys
from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

# Import pytest-mock if available
pytest_plugins = ["pytest_mock"]

os.environ.setdefault("GHAUTO_APP_ENV", "dev")
os.environ.setdefault("GHAUTO_DATABASE_URL", "sqlite:///./test_github_automator.db")

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_db() -> Iterator[None]:
    db_path = Path("test_github_automator.db")
    if db_path.exists():
        db_path.unlink()
    yield
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client

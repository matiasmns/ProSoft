import shutil
from pathlib import Path

import pytest

import app.models  # noqa: F401
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine
from app.main import app
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def reset_database() -> None:
    storage_dir = Path(get_settings().storage_dir)
    if storage_dir.exists():
        shutil.rmtree(storage_dir)

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    if storage_dir.exists():
        shutil.rmtree(storage_dir)


@pytest.fixture
def client() -> TestClient:
    with TestClient(app) as test_client:
        yield test_client
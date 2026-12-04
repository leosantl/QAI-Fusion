import os

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://qai_fusion:change-me@localhost:5432/qai_fusion_test",
)
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.v1.routes import ai as ai_routes
from app.api.v1.routes import hybrid as hybrid_routes
from app.api.v1.routes import qml as qml_routes
from app.api.v1.routes.datasets import _get_storage
from app.core.config import get_settings
from app.domain import models  # noqa: F401
from app.infrastructure.database import Base, get_db
from app.infrastructure.storage import LocalObjectStorage
from app.main import app

settings = get_settings()
engine = create_engine(settings.database_url, future=True)
TestSessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    future=True,
    join_transaction_mode="create_savepoint",
)


@pytest.fixture(scope="session", autouse=True)
def _create_schema():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestSessionLocal(bind=connection)
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def client(db_session, tmp_path):
    def _override_get_db():
        yield db_session

    test_storage = LocalObjectStorage(str(tmp_path / "storage"))

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[_get_storage] = lambda: test_storage
    app.dependency_overrides[ai_routes._get_storage] = lambda: test_storage
    app.dependency_overrides[qml_routes._get_storage] = lambda: test_storage
    app.dependency_overrides[hybrid_routes._get_storage] = lambda: test_storage
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

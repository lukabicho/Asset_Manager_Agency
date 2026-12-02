"""Integration test fixtures wired to isolated test databases in Docker."""
from io import BytesIO
import os
from PIL import Image
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.deps import (
    get_db,
    get_minio_manager,
    get_mongo_manager,
    get_redis_manager,
)
from app.core.celery_app import celery_app
from app.core.config import settings
from app.database.session import Base
from app.main import app
from app.managers.minio_manager import MinioManager
from app.managers.mongo_manager import MongoManager
from app.managers.redis_manager import RedisManager
from app.schemas.asset import AssetType


TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    settings.DATABASE_URL.rsplit("/", 1)[0] + "/asset_test_db",
)
TEST_REDIS_URL = os.getenv(
    "TEST_REDIS_URL",
    settings.REDIS_URL.rsplit("/", 1)[0] + "/15",
)
TEST_MONGODB_NAME = os.getenv("TEST_MONGODB_NAME", "asset_metadata_test")

test_engine = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture()
def db_session():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def test_redis():
    manager = RedisManager(redis_url=TEST_REDIS_URL)
    manager._redis_url.flushdb()
    try:
        yield manager
    finally:
        manager._redis_url.flushdb()


@pytest.fixture()
def test_mongo():
    manager = MongoManager(mongo_uri=settings.MONGODB_URI, db_name=TEST_MONGODB_NAME)
    for asset_type in AssetType:
        manager.delete_all(asset_type.value, {})
    try:
        yield manager
    finally:
        for asset_type in AssetType:
            manager.delete_all(asset_type.value, {})


@pytest.fixture()
def test_minio():
    return MinioManager()


@pytest.fixture()
def client(db_session, test_redis, test_mongo, test_minio, monkeypatch):
    """FastAPI TestClient using real Postgres/Redis/Mongo/MinIO with Celery eager mode."""
    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_redis_manager] = lambda: test_redis
    app.dependency_overrides[get_mongo_manager] = lambda: test_mongo
    app.dependency_overrides[get_minio_manager] = lambda: test_minio

    # Ensure Celery tasks running in eager mode also use the isolated test managers
    monkeypatch.setattr("app.tasks.asset_tasks.get_mongo_manager", lambda: test_mongo)
    monkeypatch.setattr("app.tasks.asset_tasks.get_minio_manager", lambda: test_minio)

    prev_eager = celery_app.conf.task_always_eager
    prev_propagates = celery_app.conf.task_eager_propagates
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        celery_app.conf.task_always_eager = prev_eager
        celery_app.conf.task_eager_propagates = prev_propagates
        app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(client) -> dict[str, str]:
    """Register and log in a test user, returning Bearer auth headers."""
    client.post(
        "/api/v1/auth/register",
        json={"email": "alice@example.com", "username": "alice", "password": "strongpassword"},
    )
    resp = client.post(
        "/api/v1/auth/login",
        data={"username": "alice", "password": "strongpassword"},
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def sample_png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (64, 64), color=(0, 128, 255)).save(buf, format="PNG")
    return buf.getvalue()

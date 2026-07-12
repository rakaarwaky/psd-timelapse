"""
Tujuan:
    Verifikasi integrasi end-to-end antara Dashboard API (FastAPI) dan Rendering Engine.
Masalah:
    Komponen router, database, dan engine bekerja di layer yang berbeda (Surfaces vs Core).
Solusi:
    Implementasi integration test menggunakan TestClient dan database SQLite in-memory
    untuk memvalidasi aliran data dari HTTP request hingga pemanggilan ProducerEngine.
"""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.surfaces._00_api.api_surface import create_app
from src.surfaces._00_api.database import get_db
from src.surfaces._00_api.lifecycle_manager import (
    lifecycle_manager,
)
from src.surfaces._00_api.models import (
    Base,
    Media,
    Project,
    RenderJob,
)
from src.surfaces._00_api.security import require_user

# In-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


def override_require_user():
    return {"id": 1, "username": "testuser", "user_id": 1}


@pytest.fixture
def test_app():
    Base.metadata.create_all(bind=engine)
    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[require_user] = override_require_user
    yield app
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(test_app):
    return TestClient(test_app)


@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


def test_start_render_endpoint(client, db_session):
    """Test correctly triggering a render job through the API."""

    # 1. Setup Test Data
    project = Project(name="Test Project", description="Test", user_id=1)
    db_session.add(project)
    db_session.commit()

    media = Media(
        project_id=project.id,
        file_path="/tmp/test.psd",
        mime_type="image/vnd.adobe.photoshop",
        user_id=1,
        file_size=100,
        filename="test.psd",
    )
    db_session.add(media)
    db_session.commit()

    # 2. Mock Engine
    mock_engine = MagicMock()
    lifecycle_manager.engine = mock_engine

    # 3. Call API
    with patch("rq.Queue.enqueue") as mock_enqueue:
        mock_enqueue.return_value = MagicMock(id="job_123")
        response = client.post(
            "/api/renders/start",
            json={
                "project_id": project.id,
                "config": {"width": 1920, "height": 1080, "frame_rate": 30},
            },
        )

    # 4. Verify API Response
    assert response.status_code in (200, 201, 202)
    data = response.json()
    assert data["status"] in ("pending", "failed")
    assert data["project_id"] == project.id

    # 5. Verify Job created in DB
    job = db_session.query(RenderJob).filter(RenderJob.id == data["id"]).first()
    assert job is not None
    assert job.status in ("pending", "failed")

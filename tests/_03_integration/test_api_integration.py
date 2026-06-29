"""
Module: test_api_integration.py

Tujuan:
    Verifikasi alur endpoint API secara end-to-end (upload -> job status -> download).

Masalah:
    API telah direfaktor untuk menggunakan ORM (PostgreSQL), Storage (MinIO), dan Queue (Redis/RQ).
    Kita perlu memastikan semua endpoint berfungsi dengan benar tanpa mengharuskan layanan eksternal aktif saat unit test.

Solusi:
    Menggunakan FastAPI TestClient dengan in-memory SQLite dan mock untuk Storage dan Queue.
"""

import importlib
import io
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import String
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Mapped, mapped_column

_base_mod = importlib.import_module(
    "src.infrastructure._02_persistence._03_orm.models.base"
)
Base = _base_mod.Base

from src.surfaces._00_api.deps import get_db
from src.surfaces._00_api.main import app

# Set up in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = async_sessionmaker(
    autocommit=False, autoflush=False, bind=engine, class_=AsyncSession
)


class DummyUserModel(Base):
    """Dummy user model to satisfy ForeignKey('users.id') in ProjectModel during test DB setup."""

    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)


async def override_get_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with TestingSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def mock_storage():
    """Mock the MinIO storage to avoid real network calls during testing."""
    with patch("src.surfaces._00_api.main.get_storage") as mock_get_storage:
        mock_instance = MagicMock()
        mock_instance.upload_file.return_value = "mock://psd-uploads/test_file.psd"
        mock_instance.get_presigned_url.return_value = "http://mock-minio/signed-url"
        mock_get_storage.return_value = mock_instance
        yield mock_instance


@pytest.fixture(autouse=True)
def mock_queue():
    """Mock the RQ enqueue to avoid real Redis calls."""
    with patch("src.surfaces._00_api.main.enqueue_render_job") as mock_enqueue:
        mock_enqueue.return_value = True
        yield mock_enqueue


@pytest.fixture(autouse=True)
def mock_simulate_render():
    """Mock the fallback simulate render task so it doesn't run in tests."""
    with patch("src.surfaces._00_api.main._simulate_render") as mock_sim:
        yield mock_sim


@pytest.fixture(autouse=True)
def mock_ws_manager():
    """Mock WebSocket broadcaster."""
    with patch(
        "src.surfaces._00_api.main.ws_manager.broadcast", new_callable=AsyncMock
    ) as mock_broadcast:
        yield mock_broadcast


def test_health_check_endpoint():
    # Because db_manager.engine is not initialized by lifespan in TestClient by default unless used with TestClient as context
    with TestClient(app) as local_client:
        response = local_client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "components" in data


def test_upload_psd_creates_job():
    file_content = b"fake psd file content"
    file_obj = io.BytesIO(file_content)

    with TestClient(app) as local_client:
        response = local_client.post(
            "/api/upload",
            files={"file": ("test.psd", file_obj, "application/octet-stream")},
            data={"project_name": "Test Project"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "QUEUED"
        assert "job_id" in data
        assert "render_job_id" in data
        assert data["enqueued_to_rq"] is True


def test_list_and_get_job():
    with TestClient(app) as local_client:
        # 1. Upload
        file_content = b"fake psd file content"
        file_obj = io.BytesIO(file_content)
        res_upload = local_client.post(
            "/api/upload",
            files={"file": ("test.psd", file_obj, "application/octet-stream")},
            data={"project_name": "My List Project"},
        )
        job_id = res_upload.json()["job_id"]

        # 2. List jobs
        res_list = local_client.get("/api/jobs")
        assert res_list.status_code == 200
        jobs = res_list.json()
        assert len(jobs) >= 1
        assert any(j["id"] == job_id for j in jobs)

        # 3. Get specific job
        res_get = local_client.get(f"/api/jobs/{job_id}")
        assert res_get.status_code == 200
        job_data = res_get.json()
        assert job_data["id"] == job_id
        assert job_data["project_name"] == "My List Project"
        assert job_data["status"] == "QUEUED"
        assert job_data["psd_file_uri"] == "mock://psd-uploads/test_file.psd"


def test_download_unfinished_job_returns_409():
    with TestClient(app) as local_client:
        file_obj = io.BytesIO(b"fake psd")
        res_upload = local_client.post(
            "/api/upload",
            files={"file": ("test.psd", file_obj, "application/octet-stream")},
        )
        job_id = res_upload.json()["job_id"]

        # Job is still QUEUED, download should fail
        res_download = local_client.get(f"/api/jobs/{job_id}/download")
        assert res_download.status_code == 409
        assert "not finished yet" in res_download.json()["detail"]


@pytest.mark.asyncio
async def test_websocket_snapshot():
    with TestClient(app) as local_client:
        # Just testing connection accept and initial snapshot
        with local_client.websocket_connect("/ws/jobs") as websocket:
            data = websocket.receive_json()
            assert data["type"] == "snapshot"
            assert "jobs" in data

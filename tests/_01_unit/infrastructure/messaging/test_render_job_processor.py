"""
Tujuan:
    Provide unit tests for RenderJobProcessor.
Masalah:
    Job processing ties together storage, DB, parse, and render engines asynchronously.
Solusi:
    Mock storage, DB, and capabilities to test the happy path and error paths seamlessly.
"""

from unittest.mock import MagicMock

import pytest


class DummyJob:
    def __init__(self):
        self.status = "PENDING"
        self.progress = 0.0
        self.output_path = None
        self.error_message = None


class DummyResult:
    def __init__(self, job):
        self.job = job

    def scalar_one_or_none(self):
        return self.job


class DummySession:
    def __init__(self, job):
        self.job = job

    async def execute(self, *args, **kwargs):
        return DummyResult(self.job)

    async def commit(self):
        pass


class DummyFactory:
    def __init__(self):
        self.job = DummyJob()

    def __call__(self):
        return self

    async def __aenter__(self):
        return DummySession(self.job)

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass


@pytest.fixture
def mocks():
    storage = MagicMock()
    del storage._adapter
    # Mocking storage adapter fallback paths
    storage.upload_file.return_value = {
        "success": True,
        "uri": "s3://renders/p1/j1.mp4",
    }

    # Ensure it doesn't trigger S3 specific paths unintentionally,
    # or explicitly mock S3 responses to prevent unpacking errors.
    storage.parse_s3_uri.return_value = ("bucket", "key")
    storage.download_file.return_value = {"success": True}

    db_factory = DummyFactory()
    job_mock = db_factory.job

    scripting = MagicMock()
    scripting.parse_psd_to_script.return_value = {"stub": False, "timeline": True}

    rendering = MagicMock()

    return storage, db_factory, scripting, rendering, None, job_mock


@pytest.mark.asyncio
async def test_render_job_processor_happy_path(mocks, tmp_path):
    storage, db_factory, scripting, rendering, _, job_mock = mocks

    from src.infrastructure._04_messaging._03_queue.render_job_processor import (
        RenderJobProcessor,
    )

    processor = RenderJobProcessor(
        storage_adapter=storage,
        db_session_factory=db_factory,
        scripting_director=scripting,
        rendering_director=rendering,
        work_dir=str(tmp_path),
    )

    dummy_psd = tmp_path / "dummy.psd"
    dummy_psd.write_text("psd data")

    job_data = {
        "job_id": "job_123",
        "project_id": "proj_456",
        "psd_file_uri": str(dummy_psd),
        "render_config": {"resolution": [1920, 1080], "time_limit_seconds": 60},
    }

    # Mock renderer to create dummy output file
    def create_output(*args, **kwargs):
        with open(tmp_path / "job_123_output.mp4", "wb") as f:
            f.write(b"video data")

    rendering.run_render_loop.side_effect = create_output

    result = await processor(job_data)
    print("DEBUG_RESULT:", result)

    assert result["status"] == "FINISHED"
    assert result["job_id"] == "job_123"
    assert "video_uri" in result

    assert scripting.parse_psd_to_script.called
    assert rendering.run_render_loop.called
    assert storage.upload_called

    assert job_mock.status == "FINISHED"
    assert job_mock.progress == 100.0


@pytest.mark.asyncio
async def test_render_job_processor_error_path(mocks, tmp_path):
    storage, db_factory, scripting, rendering, _, job_mock = mocks

    scripting.parse_psd_to_script.side_effect = ValueError("Bad PSD file")

    from src.infrastructure._04_messaging._03_queue.render_job_processor import (
        RenderJobProcessor,
    )

    processor = RenderJobProcessor(
        storage_adapter=storage,
        db_session_factory=db_factory,
        scripting_director=scripting,
        rendering_director=rendering,
        work_dir=str(tmp_path),
    )

    dummy_psd = tmp_path / "dummy.psd"
    dummy_psd.write_text("psd data")

    job_data = {"job_id": "job_789", "psd_file_uri": str(dummy_psd)}

    result = await processor(job_data)

    assert result["status"] == "FAILED"
    assert "Bad PSD file" in result["error"]
    assert job_mock.status == "FAILED"
    assert "Bad PSD file" in job_mock.error_message


@pytest.mark.asyncio
async def test_render_job_processor_no_wiring_stubs(tmp_path):
    from src.infrastructure._04_messaging._03_queue.render_job_processor import (
        RenderJobProcessor,
    )

    processor = RenderJobProcessor(work_dir=str(tmp_path))

    dummy_psd = tmp_path / "dummy.psd"
    dummy_psd.write_text("psd data")

    job_data = {"job_id": "job_stub", "psd_file_uri": str(dummy_psd)}

    result = await processor(job_data)

    assert result["status"] == "FINISHED"
    assert "file://" in result["video_uri"]

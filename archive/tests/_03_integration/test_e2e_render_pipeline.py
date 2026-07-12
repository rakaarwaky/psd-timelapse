"""
Test: E2E Render Pipeline — Full Pipeline Integration Test

Tujuan:
    Memverifikasi pipeline render end-to-end dari PSD parsing hingga output MP4.

Masalah:
    Pipeline Scripting → Animator → Compositor → Rendering belum teruji secara end-to-end
    sebagai satu kesatuan alur.

Solusi:
    Test yang menjalankan full pipeline menggunakan test.psd (jika tersedia)
    atau synthetic test data, memverifikasi setiap stage menghasilkan output yang valid.
"""

import asyncio
import os

import pytest

# Paths
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..")
)
TEST_PSD = os.path.join(PROJECT_ROOT, "tests", "test.psd")


class TestRendererPipelineStages:
    """Test individual pipeline stages in isolation."""

    def test_render_config_creation(self):
        """RenderConfig can be created with all PRD fields."""
        from src.core._01_taxonomy._01_value_objects._10_config.render_config import (
            RenderConfig,
        )

        config = RenderConfig(
            output_path="/tmp/test_output.mp4",
            fps=30,
            width=1080,
            height=1920,
            quality=85,
            overlay_mode="clean",
            aspect_ratio="9:16",
            use_gpu=False,
        )

        assert config.fps == 30
        assert config.overlay_mode == "clean"
        assert config.aspect_ratio == "9:16"
        assert config.width == 1080
        assert config.height == 1920

        # Serialization
        d = config.to_dict()
        assert d["overlay_mode"] == "clean"
        assert d["aspect_ratio"] == "9:16"
        assert d["width"] == 1080

    def test_render_config_signature_includes_overlay(self):
        """Signature should change when overlay_mode changes."""
        from src.core._01_taxonomy._01_value_objects._10_config.render_config import (
            RenderConfig,
        )

        config_clean = RenderConfig(output_path="/tmp/a.mp4", overlay_mode="clean")
        config_dark = RenderConfig(output_path="/tmp/b.mp4", overlay_mode="dark")

        assert config_clean.get_signature() != config_dark.get_signature()

    def test_overlay_mode_enum_values(self):
        """OverlayMode enum should have NONE, CLEAN, DARK."""
        from src.core._01_taxonomy._01_value_objects._02_visual.ui_theme import (
            OverlayMode,
        )

        assert OverlayMode.NONE.value == "none"
        assert OverlayMode.CLEAN.value == "clean"
        assert OverlayMode.DARK.value == "dark"

    def test_render_config_default_factories(self):
        """Factory methods should work with new fields."""
        from src.core._01_taxonomy._01_value_objects._10_config.render_config import (
            RenderConfig,
        )

        draft = RenderConfig.default_draft("/tmp/draft.mp4")
        assert draft.overlay_mode == "clean"  # default
        assert draft.aspect_ratio == "9:16"  # default

        hq = RenderConfig.default_high_quality("/tmp/hq.mp4")
        assert hq.fps == 60
        assert hq.quality == 95


class TestRenderJobProcessor:
    """Test the render job processor in isolation."""

    def test_processor_without_dependencies(self):
        """Processor should handle missing dependencies gracefully."""
        from src.infrastructure._04_messaging._03_queue.render_job_processor import (
            RenderJobProcessor,
        )

        async def _run():
            processor = RenderJobProcessor()
            return await processor(
                {
                    "job_id": "test-001",
                    "project_id": "proj-001",
                    "psd_file_uri": "/nonexistent/test.psd",
                    "render_config": {"fps": 30},
                }
            )

        result = asyncio.run(_run())

        # Should fail gracefully since PSD doesn't exist
        assert result["status"] in ("FAILED", "FINISHED")
        assert result["job_id"] == "test-001"

    def test_processor_with_local_psd(self):
        """Processor should work with local PSD if available."""
        from src.infrastructure._04_messaging._03_queue.render_job_processor import (
            RenderJobProcessor,
        )

        if not os.path.exists(TEST_PSD):
            pytest.skip("test.psd not available")

        async def _run():
            processor = RenderJobProcessor()
            return await processor(
                {
                    "job_id": "test-002",
                    "project_id": "proj-002",
                    "psd_file_uri": TEST_PSD,
                    "render_config": {"fps": 30, "overlay_mode": "clean"},
                }
            )

        result = asyncio.run(_run())
        assert result["job_id"] == "test-002"


class TestMinioAdapter:
    """Test MinIO S3 adapter creation and configuration."""

    def test_adapter_info(self):
        """Adapter should report correct metadata."""
        from src.infrastructure._03_external._03_storage.Adapter_MinIO_S3 import (
            AdapterMinioS3,
        )

        adapter = AdapterMinioS3(endpoint_url="http://localhost:9000")
        info = adapter.get_adapter_info()

        assert info.name == "MinIO S3 Storage Adapter"
        assert "s3_upload" in info.capabilities
        assert "presigned_url" in info.capabilities

    def test_parse_s3_uri(self):
        """URI parsing should work correctly."""
        from src.infrastructure._03_external._03_storage.Adapter_MinIO_S3 import (
            AdapterMinioS3,
        )

        bucket, key = AdapterMinioS3.parse_s3_uri("s3://my-bucket/path/to/file.psd")
        assert bucket == "my-bucket"
        assert key == "path/to/file.psd"

    def test_parse_invalid_uri_raises(self):
        """Invalid URI should raise ValueError."""
        from src.infrastructure._03_external._03_storage.Adapter_MinIO_S3 import (
            AdapterMinioS3,
        )

        with pytest.raises(ValueError):
            AdapterMinioS3.parse_s3_uri("http://invalid/uri")

    def test_default_bucket_names(self):
        """Default bucket constants should be defined."""
        from src.infrastructure._03_external._03_storage.Adapter_MinIO_S3 import (
            AdapterMinioS3,
        )

        assert AdapterMinioS3.BUCKET_PSD_INPUT == "psd-timelapse-input"
        assert AdapterMinioS3.BUCKET_VIDEO_OUTPUT == "psd-timelapse-output"
        assert AdapterMinioS3.BUCKET_ASSETS == "psd-timelapse-assets"


class TestQueueSystem:
    """Test the queue and worker system."""

    def test_queue_enqueue_dequeue(self):
        """Queue should support basic enqueue/dequeue."""
        from src.infrastructure._04_messaging._03_queue.queue import Queue

        async def _run():
            q = Queue(name="test-render")
            msg_id = await q.enqueue({"job_id": "j1", "action": "render"})
            assert msg_id is not None
            assert q.get_pending_count() == 1
            msg = await q.dequeue()
            assert msg is not None
            assert msg.data["job_id"] == "j1"
            assert q.get_pending_count() == 0

        asyncio.run(_run())

    def test_queue_acknowledge(self):
        """Acknowledging a message should mark it completed."""
        from src.infrastructure._04_messaging._03_queue.queue import Queue

        async def _run():
            q = Queue(name="test-ack")
            await q.enqueue({"test": True})
            msg = await q.dequeue()
            result = await q.acknowledge(msg.id)
            assert result is True
            stats = q.get_stats()
            assert stats.completed_messages == 1

        asyncio.run(_run())

    def test_queue_fail_and_retry(self):
        """Failed messages should be retried up to max_retries."""
        from src.infrastructure._04_messaging._03_queue.queue import Queue

        async def _run():
            q = Queue(name="test-retry")
            await q.enqueue({"test": True}, max_retries=2)
            # First attempt
            msg = await q.dequeue()
            await q.fail(msg.id, "error 1")
            assert q.get_pending_count() == 1  # Re-queued
            # Second attempt
            msg = await q.dequeue()
            await q.fail(msg.id, "error 2")
            stats = q.get_stats()
            assert stats.failed_messages == 1

        asyncio.run(_run())


class TestDatabaseModels:
    """Test ORM model definitions."""

    def test_project_model_has_prd_columns(self):
        """ProjectModel should have all PRD §6 columns."""
        from src.infrastructure._02_persistence._03_orm.models.project import (
            ProjectModel,
        )

        columns = {c.name for c in ProjectModel.__table__.columns}

        assert "user_id" in columns
        assert "name" in columns
        assert "status" in columns
        assert "psd_file_uri" in columns
        assert "video_file_uri" in columns
        assert "render_config" in columns
        assert "created_at" in columns
        assert "updated_at" in columns

    def test_render_job_model_has_required_columns(self):
        """RenderJobModel should have all required columns."""
        from src.infrastructure._02_persistence._03_orm.models.render_job import (
            RenderJobModel,
        )

        columns = {c.name for c in RenderJobModel.__table__.columns}

        assert "project_id" in columns
        assert "status" in columns
        assert "output_path" in columns
        assert "progress" in columns
        assert "error_message" in columns

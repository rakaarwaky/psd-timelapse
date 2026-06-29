"""
Module: render_job_processor.py

Tujuan:
    Processor spesifik untuk menangani job rendering dari antrian.

Masalah:
    Logika eksekusi render harus dipisahkan dari infrastruktur queue agar mudah ditest dan dikembangkan.

Solusi:
    Menerjemahkan data pesan queue menjadi pemanggilan ke capability rendering yang sesuai.
"""

from __future__ import annotations

import logging
import os
import tempfile
from typing import Any, Dict, Optional

try:
    # Python 3.10+
    anext_compat = anext
except NameError:
    # Python 3.9 fallback
    async def anext_compat(iterator, default=None):
        try:
            return await iterator.__anext__()
        except StopAsyncIteration:
            if default is not None:
                return default
            raise


logger = logging.getLogger(__name__)


class RenderJobProcessor:
    """
    Bridges the queue worker to the capabilities pipeline.

    This processor is injected into QueueWorker as the `processor` callable.
    It manages the full lifecycle of a render job:
    Upload → Parse PSD → Animate → Composite → Render → Upload Result → Update DB.
    """

    def __init__(
        self,
        storage_adapter: Any = None,
        db_session_factory: Any = None,
        scripting_director: Any = None,
        rendering_director: Any = None,
        work_dir: Optional[str] = None,
    ):
        self._storage = storage_adapter
        self._db_factory = db_session_factory
        self._scripting = scripting_director
        self._rendering = rendering_director
        self._work_dir = work_dir or tempfile.mkdtemp(prefix="psd_render_")

        logger.info(f"RenderJobProcessor initialized, work_dir={self._work_dir}")

    async def __call__(self, job_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a single render job from the queue.

        Args:
            job_data: Dict containing:
                - job_id: str — Unique job identifier
                - project_id: str — Project this job belongs to
                - psd_file_uri: str — S3 URI to input PSD file
                - render_config: dict — Serialized RenderConfig
        """
        job_id = job_data.get("job_id", "unknown")
        project_id = job_data.get("project_id", "unknown")
        psd_uri = job_data.get("psd_file_uri", "")
        render_config = job_data.get("render_config", {})

        logger.info(f"🎬 Processing render job {job_id} (project: {project_id})")

        try:
            # ── Stage 1: Update status → STARTED ────────────────────
            await self._update_job_status(job_id, "STARTED", progress=0.0)

            # ── Stage 2: Download PSD from storage ──────────────────
            local_psd_path = await self._download_psd(psd_uri, job_id)
            await self._update_job_status(job_id, "STARTED", progress=10.0)

            # ── Stage 3: Parse PSD → Animation Script/Manifest ──────
            manifest = await self._parse_psd(local_psd_path, render_config)
            await self._update_job_status(job_id, "STARTED", progress=30.0)

            # ── Stage 4: Execute Render Pipeline ────────────────────
            output_path = await self._execute_render(manifest, render_config, job_id)
            await self._update_job_status(job_id, "STARTED", progress=80.0)

            # ── Stage 5: Upload result to storage ───────────────────
            video_uri = await self._upload_result(output_path, project_id, job_id)
            await self._update_job_status(job_id, "STARTED", progress=95.0)

            # ── Stage 6: Finalize → FINISHED ────────────────────────
            await self._update_job_status(
                job_id, "FINISHED", progress=100.0, video_uri=video_uri
            )

            logger.info(f"✅ Render job {job_id} completed → {video_uri}")
            return {
                "status": "FINISHED",
                "job_id": job_id,
                "video_uri": video_uri,
            }

        except Exception as e:
            import traceback

            traceback.print_exc()
            error_msg = f"Render job {job_id} failed: {e}"
            logger.error(f"❌ {error_msg}")
            await self._update_job_status(job_id, "FAILED", error_message=str(e))
            return {
                "status": "FAILED",
                "job_id": job_id,
                "error": str(e),
            }
        finally:
            # Cleanup temp files
            self._cleanup_workdir(job_id)

    # ── Internal Pipeline Stages ────────────────────────────────

    async def _download_psd(self, psd_uri: str, job_id: str) -> str:
        """Download PSD file from object storage to local workdir."""
        local_path = os.path.join(self._work_dir, f"{job_id}_input.psd")

        if self._storage is not None:
            # We are handed the MinIOWrapper, but we need the raw adapter to do file-path based downloads
            # as the wrapper only supports byte-level I/O for the API.
            raw_adapter = self._storage
            if hasattr(self._storage, "_adapter"):
                raw_adapter = self._storage._adapter

            logger.debug(f"Resolved raw_adapter type: {type(raw_adapter).__name__}")

            if hasattr(raw_adapter, "parse_s3_uri"):
                bucket, key = raw_adapter.parse_s3_uri(psd_uri)
                result = raw_adapter.download_file(bucket, key, local_path)
                if not result.get("success"):
                    raise RuntimeError(
                        f"Failed to download PSD: {result.get('error', 'unknown')}"
                    )
            else:
                # Fallback: treat URI as local path
                import shutil

                shutil.copy2(psd_uri, local_path)
        else:
            # No storage adapter — treat as local path
            import shutil

            shutil.copy2(psd_uri, local_path)

        logger.info(f"Downloaded PSD for job {job_id}: {local_path}")
        return local_path

    async def _parse_psd(self, psd_path: str, render_config: Dict[str, Any]) -> Any:
        """Parse PSD file into animation manifest via Scripting capability."""
        if self._scripting is not None:
            from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import (
                AssetId,
            )

            asset_id = AssetId(value=psd_path)
            manifest = self._scripting.parse_psd_to_script(
                asset_id, render_config=render_config
            )
            return manifest
        else:
            logger.warning("No scripting director wired — returning stub manifest")
            return {"source": psd_path, "config": render_config, "stub": True}

    async def _execute_render(
        self,
        manifest: Any,
        render_config: Dict[str, Any],
        job_id: str,
    ) -> str:
        """Execute render pipeline via Rendering capability."""
        output_path = os.path.join(self._work_dir, f"{job_id}_output.mp4")

        if self._rendering is not None and not getattr(manifest, "stub", False):
            # Full render via capabilities pipeline
            def progress_callback(event: Any) -> None:
                logger.debug(
                    f"Render progress job={job_id}: "
                    f"frame {getattr(event, 'current_frame', '?')}"
                )

            self._rendering.run_render_loop(
                timeline=manifest,
                compositor=None,  # Will be resolved by director's wiring
                layer_provider=lambda lid: None,
                resolution=tuple(render_config.get("resolution", [1080, 1920])),
                progress_callback=progress_callback,
                time_limit_seconds=render_config.get("time_limit_seconds"),
            )
        else:
            logger.warning(
                f"No rendering director wired — creating stub output at {output_path}"
            )
            # Create minimal stub file for testing
            with open(output_path, "wb") as f:
                f.write(b"\x00" * 1024)  # Stub placeholder

        logger.info(f"Render complete for job {job_id}: {output_path}")
        return output_path

    async def _publish_job_update(
        self,
        job_id: str,
        status: str,
        progress: float,
        current_frame: Optional[int] = None,
        total_frames: Optional[int] = None,
        video_uri: Optional[str] = None,
        error: Optional[str] = None,
    ) -> None:
        """Publish job update to Redis Pub/Sub for real-time WebSocket broadcast."""
        try:
            import json

            import redis

            from src.surfaces._00_api.queue_client import REDIS_URL

            # We use sync redis here as it's simpler for a one-off publish
            # and usually the worker thread is fine with it.
            # However, since RenderJobProcessor methods are async, we can use aioredis if preferred.
            # Given main.py uses aioredis, let's stick to consistent URLs.
            r = redis.from_url(REDIS_URL)
            message = {
                "type": "job_progress"
                if status == "STARTED"
                else "job_finished"
                if status == "FINISHED"
                else "job_failed",
                "job_id": job_id,
                "status": status,
                "progress": progress,
            }
            if current_frame is not None:
                message["current_frame"] = current_frame
            if total_frames is not None:
                message["total_frames"] = total_frames
            if video_uri:
                message["video_file_uri"] = video_uri
            if error:
                message["error"] = error

            r.publish("job_updates", json.dumps(message))
            logger.debug(f"Published job update to Redis: {job_id} -> {status}")
        except Exception as e:
            logger.warning(f"Failed to publish job update to Redis: {e}")

    async def _upload_result(
        self, output_path: str, project_id: str, job_id: str
    ) -> str:
        """Upload rendered video to object storage."""
        if self._storage is not None and hasattr(self._storage, "upload_file"):
            from src.surfaces._00_api.storage import VIDEO_BUCKET

            raw_adapter = self._storage
            if hasattr(self._storage, "_adapter"):
                raw_adapter = self._storage._adapter

            object_key = f"renders/{project_id}/{job_id}.mp4"
            upload_fn = getattr(raw_adapter, "upload_file", None)
            if (
                upload_fn
                and hasattr(upload_fn, "__code__")
                and "file_path" in upload_fn.__code__.co_varnames
            ):
                # Meaning it's the raw AdapterMinioS3 which uses file_path as param
                result = raw_adapter.upload_file(
                    file_path=output_path,
                    bucket_name=VIDEO_BUCKET,
                    object_key=object_key,
                )
            else:
                # Fallback to local storage or MinIOWrapper byte upload
                with open(output_path, "rb") as f:
                    result_uri = self._storage.upload_file(
                        f.read(), VIDEO_BUCKET, object_key
                    )
                result = {"success": True, "uri": result_uri}

            if result.get("success"):
                return result["uri"]
            else:
                raise RuntimeError(
                    f"Failed to upload result: {result.get('error', 'unknown')}"
                )
        else:
            # No storage — return local path as URI
            return f"file://{output_path}"

    async def _update_job_status(
        self,
        job_id: str,
        status: str,
        progress: float = 0.0,
        video_uri: Optional[str] = None,
        error_message: Optional[str] = None,
    ) -> None:
        """Update RenderJobModel in database."""
        if self._db_factory is None:
            logger.debug(
                f"DB not wired — skip status update: job={job_id} status={status}"
            )
            return

        try:
            from sqlalchemy import select

            from src.infrastructure._02_persistence._03_orm.models.render_job import (
                RenderJobModel,
            )

            async with self._db_factory() as session:
                # Update via ORM
                result = await session.execute(
                    select(RenderJobModel).where(RenderJobModel.id == job_id)
                )
                job = result.scalar_one_or_none()
                if job:
                    job.status = status
                    job.progress = progress
                    if video_uri:
                        job.output_path = video_uri
                    if error_message:
                        job.error_message = error_message
                    await session.commit()
                    logger.debug(
                        f"Updated job {job_id}: status={status} progress={progress}"
                    )

                    # Also publish to Redis for WebSockets
                    await self._publish_job_update(
                        job_id=job_id,
                        status=status,
                        progress=progress,
                        video_uri=video_uri,
                        error=error_message,
                    )
                else:
                    logger.warning(f"Job {job_id} not found in DB for status update")
        except Exception as e:
            logger.error(f"Failed to update job status: {e}")

    def _cleanup_workdir(self, job_id: str) -> None:
        """Remove temporary files for a completed job."""
        import glob

        pattern = os.path.join(self._work_dir, f"{job_id}_*")
        for f in glob.glob(pattern):
            try:
                os.remove(f)
                logger.debug(f"Cleaned up: {f}")
            except OSError:
                pass

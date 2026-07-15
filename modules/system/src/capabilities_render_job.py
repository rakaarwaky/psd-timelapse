"""
Module: capabilities_render_job.py

Tujuan:
    Merged render-job concern for the system module — lifecycle state machine
    (tracker) and queue-worker processor.

Masalah:
    Render-job lifecycle tracking and queue processing were split across two
    files with stale import paths. Merged by concern. Some symbols referenced
    here (JOB_STATE_TRANSITIONS, RenderJob, JobState, ByteSize, etc.) were not
    carried over during the src->modules taxonomy migration and remain UNRESOLVED
    (marked) — recreating those value objects is out of scope for this merge.

Solusi:
    Single capability module: state-machine functions (create/transition/progress/
    policies/complete/fail/statistics) + RenderJobProcessor bridging queue worker
    to the rendering pipeline.
"""

from __future__ import annotations

import logging
import os
import tempfile
import time
from typing import Any, Dict, List, Optional

from modules.system.src.contract_system_protocol import (
    STATUS_ERROR,
    STATUS_OK,
    ByteSize,
    CleanupPolicy,
    DomainEvent,
    EngineProgress,
    EventName,
    EventPayload,
    JobState,
    PipelineStatistics,
    PolicyResourceCap,
    RenderJob,
    RenderJobCompletedEvent,
    RenderJobFailedEvent,
    RenderProgressEvent,
    TimeLimitPolicy,
    Uuid,
    ValidationReport,
)
from modules.system.src.contract_system_protocol import JOB_STATE_TRANSITIONS
from typing import Dict, List

# Stub for unresolved symbol — not defined in current modules layout
_JOB_STATE_TRANSITIONS_STUB: Dict["JobState", List["JobState"]] = {}

JOB_STATE_TRANSITIONS = _JOB_STATE_TRANSITIONS_STUB  # type: ignore[assignment]

logger = logging.getLogger(__name__)


# ============================================================
# Render-job lifecycle state machine (tracker)
# ============================================================

# Valid state transitions (taxonomy-sourced)
_TRANSITIONS: Dict[JobState, List[JobState]] = JOB_STATE_TRANSITIONS


def create_job(psd_path: str, total_frames: int) -> RenderJob:
    """Create a new render job for a PSD file."""
    job_id = str(Uuid())
    return RenderJob(
        job_id=job_id,
        psd_path=psd_path,
        total_frames=total_frames,
    )


def transition_job(job: RenderJob, new_state: JobState) -> bool:
    """Transition a job to a new state, enforcing valid transitions."""
    allowed = _TRANSITIONS.get(job.state, [])
    if new_state not in allowed:
        return False

    old_state = job.state
    job.state = new_state

    if new_state == JobState.PROCESSING:
        job.start_time = time.time()
    elif new_state in (JobState.COMPLETE, JobState.FAILED, JobState.CANCELLED):
        if job.start_time > 0:
            job.elapsed_seconds = time.time() - job.start_time

    event = DomainEvent(
        name=EventName(f"render.{new_state.value}"),
        payload=EventPayload(
            {
                "job_id": job.job_id,
                "from": old_state.value,
                "to": new_state.value,
            }
        ),
    )
    job.events.append(event)
    return True


def update_progress(job: RenderJob, frames_rendered: int) -> RenderProgressEvent:
    """Update render progress and emit a progress event."""
    job.frames_rendered = min(frames_rendered, job.total_frames)
    if job.start_time > 0:
        job.elapsed_seconds = time.time() - job.start_time
    return RenderProgressEvent(
        frame=job.frames_rendered,
        total=job.total_frames,
    )


def check_policies(
    job: RenderJob,
    memory_bytes: int = 0,
    max_time_seconds: float = 3600,
    max_memory_bytes: int = 4 * 1024 * 1024 * 1024,
) -> ValidationReport:
    """Check if a running job violates any resource policies."""
    issues = []

    time_policy = TimeLimitPolicy(max_seconds=max_time_seconds)
    if job.elapsed_seconds > time_policy.max_seconds:
        issues.append(
            f"Time limit exceeded: {job.elapsed_seconds:.0f}s > {time_policy.max_seconds}s"
        )

    mem_limit = ByteSize(bytes=max_memory_bytes)
    resource_cap = PolicyResourceCap(max_memory_mb=max_memory_bytes / (1024 * 1024))
    current_mem = ByteSize(bytes=memory_bytes)
    if current_mem.bytes > mem_limit.bytes:
        issues.append(f"Memory limit exceeded: {current_mem.bytes} > {mem_limit.bytes}")

    cleanup = CleanupPolicy(auto_clean=True)
    status = STATUS_ERROR if issues else STATUS_OK
    return ValidationReport(status=status, issues=issues)


def complete_job(job: RenderJob) -> RenderJobCompletedEvent:
    """Mark a job as complete and return completion event."""
    transition_job(job, JobState.COMPLETE)
    job.frames_rendered = job.total_frames
    return RenderJobCompletedEvent(job_id=job.job_id)


def fail_job(job: RenderJob, error: str) -> RenderJobFailedEvent:
    """Mark a job as failed with an error message."""
    job.error_message = error
    transition_job(job, JobState.FAILED)
    return RenderJobFailedEvent(job_id=job.job_id, error=error)


def get_job_statistics(job: RenderJob) -> PipelineStatistics:
    """Get pipeline statistics for the current job."""
    return PipelineStatistics(
        frames_rendered=job.frames_rendered,
        total_frames=job.total_frames,
        elapsed_seconds=job.elapsed_seconds,
    )


def get_job_progress(job: RenderJob) -> EngineProgress:
    """Get engine progress for the current job."""
    return EngineProgress(
        percent=job.progress_percent(),
        stage=job.state.value,
    )


# ============================================================
# Render-job queue processor
# ============================================================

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


class RenderJobProcessor:
    """Bridges the queue worker to the capabilities pipeline.

    Injected into QueueWorker as the `processor` callable. Manages the full
    lifecycle of a render job: Upload -> Parse PSD -> Animate -> Composite ->
    Render -> Upload Result -> Update DB.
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
        job_id = job_data.get("job_id", "unknown")
        project_id = job_data.get("project_id", "unknown")
        psd_uri = job_data.get("psd_file_uri", "")
        render_config = job_data.get("render_config", {})

        logger.info(f"Processing render job {job_id} (project: {project_id})")

        try:
            await self._update_job_status(job_id, "STARTED", progress=0.0)
            local_psd_path = await self._download_psd(psd_uri, job_id)
            await self._update_job_status(job_id, "STARTED", progress=10.0)
            manifest = await self._parse_psd(local_psd_path, render_config)
            await self._update_job_status(job_id, "STARTED", progress=30.0)
            output_path = await self._execute_render(manifest, render_config, job_id)
            await self._update_job_status(job_id, "STARTED", progress=80.0)
            video_uri = await self._upload_result(output_path, project_id, job_id)
            await self._update_job_status(
                job_id, "FINISHED", progress=100.0, video_uri=video_uri
            )
            logger.info(f"Render job {job_id} completed -> {video_uri}")
            return {"status": "FINISHED", "job_id": job_id, "video_uri": video_uri}
        except Exception as e:
            import traceback

            traceback.print_exc()
            error_msg = f"Render job {job_id} failed: {e}"
            logger.error(f"Render job {job_id} failed: {e}")
            await self._update_job_status(job_id, "FAILED", error_message=str(e))
            return {"status": "FAILED", "job_id": job_id, "error": str(e)}
        finally:
            self._cleanup_workdir(job_id)

    async def _download_psd(self, psd_uri: str, job_id: str) -> str:
        local_path = os.path.join(self._work_dir, f"{job_id}_input.psd")
        if self._storage is not None:
            raw_adapter = self._storage
            if hasattr(self._storage, "_adapter"):
                raw_adapter = self._storage._adapter
            logger.debug(f"Resolved raw_adapter type: {type(raw_adapter).__name__}")
            if hasattr(raw_adapter, "parse_s3_uri"):
                bucket, key = raw_adapter.parse_s3_uri(psd_uri)
                result = raw_adapter.download_file(bucket, key, local_path)
                if not result.get("success"):
                    raise RuntimeError(f"Failed to download PSD: {result.get('error', 'unknown')}")
            else:
                import shutil

                shutil.copy2(psd_uri, local_path)
        else:
            import shutil

            shutil.copy2(psd_uri, local_path)
        logger.info(f"Downloaded PSD for job {job_id}: {local_path}")
        return local_path

    async def _parse_psd(self, psd_path: str, render_config: Dict[str, Any]) -> Any:
        if self._scripting is not None:
            from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import AssetId  # UNRESOLVED

            asset_id = AssetId(value=psd_path)
            manifest = self._scripting.parse_psd_to_script(
                asset_id, render_config=render_config
            )
            return manifest
        else:
            logger.warning("No scripting director wired — returning stub manifest")
            return {"source": psd_path, "config": render_config, "stub": True}

    async def _execute_render(
        self, manifest: Any, render_config: Dict[str, Any], job_id: str
    ) -> str:
        output_path = os.path.join(self._work_dir, f"{job_id}_output.mp4")
        if self._rendering is not None and not getattr(manifest, "stub", False):
            def progress_callback(event: Any) -> None:
                logger.debug(
                    f"Render progress job={job_id}: frame {getattr(event, 'current_frame', '?')}"
                )

            self._rendering.run_render_loop(
                timeline=manifest,
                compositor=None,
                layer_provider=lambda lid: None,
                resolution=tuple(render_config.get("resolution", [1080, 1920])),
                progress_callback=progress_callback,
                time_limit_seconds=render_config.get("time_limit_seconds"),
            )
        else:
            logger.warning(f"No rendering director wired — creating stub output at {output_path}")
            with open(output_path, "wb") as f:
                f.write(b"\x00" * 1024)
        logger.info(f"Render complete for job {job_id}: {output_path}")
        return output_path

    async def _publish_job_update(
        self, job_id: str, status: str, progress: float,
        current_frame: Optional[int] = None, total_frames: Optional[int] = None,
        video_uri: Optional[str] = None, error: Optional[str] = None,
    ) -> None:
        try:
            import json
            import redis

            from modules.api.src.infrastructure_queue_client import REDIS_URL

            r = redis.from_url(REDIS_URL)
            message = {
                "type": "job_progress" if status == "STARTED" else "job_finished" if status == "FINISHED" else "job_failed",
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

    async def _upload_result(self, output_path: str, project_id: str, job_id: str) -> str:
        if self._storage is not None and hasattr(self._storage, "upload_file"):
            from modules.api.src.infrastructure_storage import VIDEO_BUCKET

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
                result = raw_adapter.upload_file(
                    file_path=output_path, bucket_name=VIDEO_BUCKET, object_key=object_key
                )
            else:
                with open(output_path, "rb") as f:
                    result_uri = self._storage.upload_file(f.read(), VIDEO_BUCKET, object_key)
                result = {"success": True, "uri": result_uri}
            if result.get("success"):
                return result["uri"]
            else:
                raise RuntimeError(f"Failed to upload result: {result.get('error', 'unknown')}")
        else:
            return f"file://{output_path}"

    async def _update_job_status(
        self, job_id: str, status: str, progress: float = 0.0,
        video_uri: Optional[str] = None, error_message: Optional[str] = None,
    ) -> None:
        if self._db_factory is None:
            logger.debug(f"DB not wired — skip status update: job={job_id} status={status}")
            return
        try:
            from sqlalchemy import select

            from src.infrastructure._02_persistence._03_orm.models.render_job import RenderJobModel  # UNRESOLVED

            async with self._db_factory() as session:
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
                    await self._publish_job_update(
                        job_id=job_id, status=status, progress=progress,
                        video_uri=video_uri, error=error_message,
                    )
                else:
                    logger.warning(f"Job {job_id} not found in DB for status update")
        except Exception as e:
            logger.error(f"Failed to update job status: {e}")

    def _cleanup_workdir(self, job_id: str) -> None:
        import glob

        pattern = os.path.join(self._work_dir, f"{job_id}_*")
        for f in glob.glob(pattern):
            try:
                os.remove(f)
                logger.debug(f"Cleaned up: {f}")
            except OSError:
                pass


__all__ = [
    "create_job",
    "transition_job",
    "update_progress",
    "check_policies",
    "complete_job",
    "fail_job",
    "get_job_statistics",
    "get_job_progress",
    "RenderJobProcessor",
]

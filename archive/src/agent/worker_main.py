"""
Module: worker_main.py

Purpose:
    Entry point for background worker using RQ (Redis Queue).
"""

import asyncio
import os
import sys
import traceback
from datetime import datetime, timezone

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../..")))
os.environ["APP_MODE"] = "worker"

import redis
from rq import Connection, Queue, Worker

from src.infrastructure._01_platform._02_observability.Logger_Structured import logger
from src.surfaces._00_api.database import get_db
from src.surfaces._00_api.lifecycle_manager import (
    lifecycle_manager,
)
from src.surfaces._00_api.models import RenderJob


def _sync_progress_callback(job_id: int, progress_info: any):
    percent = getattr(progress_info, "percent", 0.0)
    db_gen = get_db()
    db = next(db_gen)
    try:
        job = db.query(RenderJob).filter(RenderJob.id == job_id).first()
        if job:
            job.progress = float(percent)
            job.status = "running"
            db.commit()
    except Exception as exc:
        logger.error(f"Failed to update progress: {exc}")
    finally:
        db.close()


def render_job_handler(project_id: str, job_id: str, psd_uri: str, render_config: dict):
    logger.info(
        f"Starting background render job id: {job_id} for project: {project_id}"
    )
    logger.info(f"PSD URI: {psd_uri}")

    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

    if not lifecycle_manager.engine:
        logger.info("Initializing LifecycleManager manually for worker...")
        loop.run_until_complete(lifecycle_manager.startup())

    engine = lifecycle_manager.engine
    if not engine:
        raise RuntimeError("ProducerEngine not initialized.")

    db_gen = get_db()
    db = next(db_gen)

    try:
        render_record = db.query(RenderJob).filter(RenderJob.id == int(job_id)).first()
        if render_record:
            render_record.status = "running"
            render_record.started_at = datetime.now(timezone.utc)
            db.commit()

        # Paths
        output_dir = "/storage/renders"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        output_path = os.path.join(output_dir, f"{job_id}_output.mp4")

        # Start execution
        logger.info(f"Generating video for project {project_id} -> {output_path}")
        engine.generate_video(
            psd_path=psd_uri,
            output_path=output_path,
            width=render_config.get("width", 1920),
            height=render_config.get("height", 1080),
            fps=render_config.get("frame_rate", 30),
            progress_callback=lambda info: _sync_progress_callback(int(job_id), info),
        )

        logger.info(f"Video {job_id} computation complete")

        # Upload to MinIO if enabled
        from src.infrastructure._01_platform._01_config.Config_Loader import config

        use_s3 = config.get("USE_S3_STORAGE", "false").lower() == "true"

        final_output_path = output_path
        if use_s3 and os.path.exists(output_path):
            try:
                from src.surfaces._00_api.storage import get_storage

                logger.info(f"Uploading {output_path} to S3...")
                storage = get_storage()
                bucket = config.get("MINIO_VIDEO_BUCKET", "video-outputs")
                s3_key = f"renders/{job_id}_output.mp4"

                with open(output_path, "rb") as f:
                    file_data = f.read()

                uri = storage.upload_file(
                    file_data=file_data,
                    bucket=bucket,
                    key=s3_key,
                    content_type="video/mp4",
                )
                final_output_path = uri
                logger.info(f"Successfully uploaded to {uri}")

                # Cleanup local file
                try:
                    os.remove(output_path)
                except OSError:
                    pass

            except Exception as upload_err:
                logger.error(f"Failed to upload to S3: {upload_err}")
                # Fallback to local path

        # Complete
        db.refresh(render_record)
        render_record.status = "completed"
        render_record.progress = 100.0
        render_record.output_path = final_output_path
        render_record.completed_at = datetime.now(timezone.utc)
        db.commit()

        return {"status": "success", "job_id": job_id, "output": output_path}

    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}\n{traceback.format_exc()}")
        db.rollback()
        render_record = db.query(RenderJob).filter(RenderJob.id == int(job_id)).first()
        if render_record:
            render_record.status = "failed"
            render_record.error_message = str(e)
            render_record.completed_at = datetime.now(timezone.utc)
            db.commit()
        raise e
    finally:
        db.close()


def main():
    redis_host = os.environ.get("REDIS_HOST", "redis")
    redis_port = os.environ.get("REDIS_PORT", "6379")
    redis_url = os.environ.get("REDIS_URL", f"redis://{redis_host}:{redis_port}/0")
    redis_conn = redis.from_url(redis_url)
    queues = ["render_queue"]

    logger.info(f"🚀 Starting PSD Timelapse Worker (Mode: {os.getenv('APP_MODE')})")

    with Connection(redis_conn):
        worker = Worker(map(Queue, queues))
        worker.work()


if __name__ == "__main__":
    main()

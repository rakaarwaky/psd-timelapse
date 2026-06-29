"""
Module: queue_client.py — Redis/RQ Job Enqueue Client for API

Tujuan:
    Enqueue render jobs to Redis/RQ from the API upload endpoint.

Masalah:
    MVP used asyncio.create_task() for in-process simulation.
    Production needs Redis/RQ for distributed background workers.

Solusi:
    Provide enqueue_render_job() that pushes to an RQ queue,
    with fallback to in-process asyncio when Redis is unavailable.
"""

import logging
import os
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
QUEUE_NAME = os.getenv("RQ_QUEUE_NAME", "psd_render_tasks")


def _get_rq_queue():
    """Get configured RQ queue connected to Redis."""
    try:
        import redis
        from rq import Queue

        conn = redis.from_url(REDIS_URL)
        conn.ping()  # Verify connectivity
        queue = Queue(QUEUE_NAME, connection=conn)
        logger.info(f"✅ RQ queue '{QUEUE_NAME}' connected to Redis")
        return queue
    except Exception as e:
        logger.warning(f"Redis/RQ unavailable ({e}), using in-process fallback")
        return None


# Module-level queue (lazy init)
_rq_queue = None
_queue_initialized = False


def get_queue():
    """Get or create RQ queue (lazy singleton)."""
    global _rq_queue, _queue_initialized
    if not _queue_initialized:
        _rq_queue = _get_rq_queue()
        _queue_initialized = True
    return _rq_queue


def enqueue_render_job(
    job_id: str,
    project_id: str,
    psd_file_uri: str,
    render_config: Optional[Dict[str, Any]] = None,
) -> bool:
    """
    Enqueue a render job to Redis/RQ.

    Args:
        job_id: Unique render job identifier
        project_id: Parent project ID
        psd_file_uri: URI to uploaded PSD file in storage
        render_config: Render configuration parameters

    Returns:
        True if enqueued to RQ, False if fallback used
    """
    job_data = {
        "job_id": job_id,
        "project_id": project_id,
        "psd_file_uri": psd_file_uri,
        "render_config": render_config or {},
    }

    queue = get_queue()
    if queue is not None:
        logger.info(f"Submitting job {job_id} to queue {QUEUE_NAME} ({queue.name})...")
        try:
            job = queue.enqueue(
                "worker.process_render_job",
                job_data,
                job_id=f"render-{job_id}",
                job_timeout="1h",
                result_ttl=86400,  # Keep result for 24h
            )
            logger.info(
                f"✅ Job {job_id} successfully enqueued to RQ queue '{QUEUE_NAME}' with ID {job.id}"
            )
            return True
        except Exception as e:
            logger.error(f"Failed to enqueue job {job_id}: {e}")
            # Raise so the API 500s instead of silently returning False
            raise e
    else:
        logger.info(f"RQ unavailable — job {job_id} will use in-process fallback")
        return False

"""
Module: audit_logger.py

Purpose:
    Recording important activity history (Audit Trail).

Problem:
    For compliance and security, every administrative action or significant job status change must be permanently recorded.

Solution:
    Provides specialized logging service that records user metadata, time, and action details to persistent storage.
"""

import asyncio
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from sqlalchemy import text

from src.infrastructure._02_persistence._01_foundations.database_manager import (
    db_manager,
)


class AuditLogger:
    """
    Specialized logger for security and compliance auditing.
    Logs sensitive events to a separate audit log file.
    """

    def __init__(self, log_path: str = "logs/audit.log"):
        self.log_path = Path(log_path)
        self._ensure_log_dir()

    def _ensure_log_dir(self):
        if not self.log_path.parent.exists():
            self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(
        self,
        action: str,
        actor: str,
        resource: str,
        status: str = "SUCCESS",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Log an audit event.
        """
        event_id = str(uuid.uuid4())
        timestamp = datetime.now(timezone.utc)

        event = {
            "timestamp": timestamp.isoformat() + "Z",
            "event_id": event_id,
            "actor": actor,
            "action": action,
            "resource": resource,
            "status": status,
            "metadata": metadata or {},
        }

        # 1. Write to File (Primary Fail-safe)
        try:
            with open(self.log_path, "a") as f:
                f.write(json.dumps(event) + "\n")
        except Exception as e:
            import sys

            print(f"CRITICAL: Failed to write audit log! {e}", file=sys.stderr)

        # 2. Persist to DB (Async Best Effort)
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(
                self._persist_to_db(
                    event_id, timestamp, actor, action, resource, status, metadata or {}
                )
            )
        except RuntimeError:
            pass

        return event_id

    async def _persist_to_db(
        self,
        event_id: str,
        timestamp: datetime,
        actor: str,
        action: str,
        resource: str,
        status: str,
        metadata: Dict[str, Any],
    ):
        """Persist audit event to database."""
        try:
            if not db_manager.engine:
                return

            query = text("""
                INSERT INTO system_audits (event_id, timestamp, actor, action, resource, status, metadata)
                VALUES (:event_id, :timestamp, :actor, :action, :resource, :status, :metadata)
            """)

            async for session in db_manager.get_session():
                await session.execute(
                    query,
                    {
                        "event_id": event_id,
                        "timestamp": timestamp,
                        "actor": actor,
                        "action": action,
                        "resource": resource,
                        "status": status,
                        "metadata": json.dumps(metadata),
                    },
                )
                await session.commit()

        except Exception:
            pass


# Global Audit Logger
audit_logger = AuditLogger()

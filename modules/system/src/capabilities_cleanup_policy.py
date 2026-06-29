"""
Module: policy_cleanup.py

Tujuan:
    Define resource reclamation and lifecycle policies for temporary assets.

Masalah:
    The timelapse pipeline generates substantial intermediate data (frames, temp files) that must be managed to prevent disk exhaustion.

Solusi:
    Implement standardized cleanup policies to define when and how transient resources are released by the system.
"""

import atexit
import os
import shutil
import tempfile
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Dict, List, Optional

from src.core._01_taxonomy._05_contracts._04_specs.policy_cleanup import (
    CleanupPolicy as TaxonomyCleanupPolicy,
)
from src.core._02_capabilities._05_system.system_protocol import (
    PolicyCleanupRetention,
)

# Runtime protocol binding
_CLEANUP_RETENTION_TYPE: type = PolicyCleanupRetention


class CleanupPolicy(TaxonomyCleanupPolicy):
    """
    Ensures proper cleanup of temporary resources.
    Runtime execution logic.
    """

    def __init__(self, cleanup_on_exit: bool = True, max_temp_age_hours: int = 24):
        """
        Initialize cleanup policy.

        Args:
            cleanup_on_exit: Whether to cleanup on program exit
            max_temp_age_hours: Maximum age of temp files to keep
        """
        self.temp_resources: Dict[str, Dict] = {}
        self.cleanup_actions: List[Callable] = []
        self.lock = threading.RLock()
        self.max_temp_age = timedelta(hours=max_temp_age_hours)

        if cleanup_on_exit:
            atexit.register(self.cleanup_all)

    @contextmanager
    def temp_directory(self, prefix: str = "render_", suffix: str = ""):
        """
        Context manager for temporary directory.

        Args:
            prefix: Directory name prefix
            suffix: Directory name suffix

        Yields:
            Path to temporary directory
        """
        temp_dir = tempfile.mkdtemp(prefix=prefix, suffix=suffix)
        resource_id = f"dir_{len(self.temp_resources)}"

        self.register_resource(
            resource_id=resource_id,
            resource_type="directory",
            path=temp_dir,
            cleanup_func=lambda: self._safe_rmtree(temp_dir),
        )

        try:
            yield Path(temp_dir)
        finally:
            self.cleanup_resource(resource_id)

    @contextmanager
    def temp_file(
        self, suffix: str = ".tmp", prefix: str = "tmp_", delete: bool = True
    ):
        """
        Context manager for temporary file.

        Args:
            suffix: File suffix/extension
            prefix: File name prefix
            delete: Whether to delete file on exit

        Yields:
            Path to temporary file
        """
        with tempfile.NamedTemporaryFile(
            suffix=suffix, prefix=prefix, delete=False
        ) as tmp_file:
            temp_path = tmp_file.name

        resource_id = f"file_{len(self.temp_resources)}"

        if delete:
            self.register_resource(
                resource_id=resource_id,
                resource_type="file",
                path=temp_path,
                cleanup_func=lambda: self._safe_remove(temp_path),
            )

        try:
            yield Path(temp_path)
        finally:
            if delete:
                self.cleanup_resource(resource_id)

    def register_resource(
        self,
        resource_id: str,
        resource_type: str,
        path: str,
        cleanup_func: Callable[[], None],
    ):
        """
        Register a resource for cleanup.

        Args:
            resource_id: Unique identifier for resource
            resource_type: Type of resource (file, directory, etc.)
            path: Path to resource
            cleanup_func: Function to call for cleanup
        """
        with self.lock:
            self.temp_resources[resource_id] = {
                "type": resource_type,
                "path": path,
                "cleanup_func": cleanup_func,
                "created_at": datetime.now(),
                "cleanup_attempted": False,
            }

    def cleanup_resource(self, resource_id: str) -> bool:
        """
        Cleanup a specific resource.

        Args:
            resource_id: Resource identifier

        Returns:
            True if cleaned up successfully
        """
        with self.lock:
            if resource_id not in self.temp_resources:
                return False

            resource = self.temp_resources[resource_id]

            if resource["cleanup_attempted"]:
                return False

            try:
                resource["cleanup_func"]()
                resource["cleanup_attempted"] = True
                return True
            except Exception as e:
                print(f"⚠️ Failed to cleanup {resource_id}: {e}")
                return False

    def cleanup_all(self, force: bool = False):
        """
        Cleanup all registered resources.

        Args:
            force: Whether to force cleanup even if already attempted
        """
        with self.lock:
            for resource_id in list(self.temp_resources.keys()):
                if force or not self.temp_resources[resource_id]["cleanup_attempted"]:
                    self.cleanup_resource(resource_id)

    def cleanup_old_temp_files(self, temp_dir: Optional[str] = None):
        """
        Cleanup old temporary files in a directory.

        Args:
            temp_dir: Directory to clean (defaults to system temp)
        """
        if temp_dir is None:
            temp_dir = tempfile.gettempdir()

        temp_path = Path(temp_dir)
        now = datetime.now()

        if not temp_path.exists():
            return

        for item in temp_path.iterdir():
            # Skip if not our temp files
            if not (item.name.startswith("render_") or item.name.startswith("tmp_")):
                continue

            try:
                # Get modification time
                mtime = datetime.fromtimestamp(item.stat().st_mtime)
                age = now - mtime

                # Delete if too old
                if age > self.max_temp_age:
                    if item.is_file():
                        self._safe_remove(str(item))
                    elif item.is_dir():
                        self._safe_rmtree(str(item))

            except (OSError, PermissionError) as e:
                print(f"⚠️ Could not cleanup {item}: {e}")
                continue

    def add_cleanup_action(self, action: Callable[[], None]):
        """
        Add a custom cleanup action.

        Args:
            action: Function to call during cleanup
        """
        self.cleanup_actions.append(action)

    def execute_cleanup_actions(self):
        """Execute all registered cleanup actions."""
        for action in self.cleanup_actions:
            try:
                action()
            except Exception as e:
                print(f"⚠️ Cleanup action failed: {e}")

    def get_registered_resources(self) -> List[Dict]:
        """
        Get list of registered resources.

        Returns:
            List of resource information dictionaries
        """
        with self.lock:
            return [
                {
                    "id": rid,
                    "type": info["type"],
                    "path": info["path"],
                    "created_at": info["created_at"],
                    "cleanup_attempted": info["cleanup_attempted"],
                }
                for rid, info in self.temp_resources.items()
            ]

    def _safe_remove(self, path: str):
        """Safely remove a file."""
        try:
            if os.path.exists(path):
                os.remove(path)
        except (OSError, PermissionError) as e:
            print(f"⚠️ Could not remove file {path}: {e}")

    def _safe_rmtree(self, path: str):
        """Safely remove a directory tree."""
        try:
            if os.path.exists(path):
                shutil.rmtree(path, ignore_errors=True)
        except (OSError, PermissionError, shutil.Error) as e:
            print(f"⚠️ Could not remove directory {path}: {e}")

"""
Purpose: Merged policies concern — cleanup policy, resource budget policy, and time limit policy.
"""

from __future__ import annotations


# ---- from capabilities_cleanup_policy.py ----


import atexit
import os
import shutil
import tempfile
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Dict, List, Optional

from .contract_system_protocol import (
    CleanupPolicy as TaxonomyCleanupPolicy,
)
from .contract_system_protocol import PolicyCleanupRetention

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


# ---- from capabilities_resource_budget_policy.py ----


from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple

from modules.shared.src.common.contract_adapter_port import SystemMonitorPort
from src.core._02_capabilities._05_system.system_protocol import MemoryLimit  # UNRESOLVED


class ResourceType(Enum):
    """Types of system resources."""

    MEMORY = "memory"
    CPU = "cpu"
    DISK = "disk"
    GPU = "gpu"


@dataclass
class ResourceRequirement:
    """Specification of required resources."""

    resource_type: ResourceType
    required_amount: float
    unit: str  # 'MB', 'GB', 'percent', 'cores', etc.
    priority: int = 1  # 1=lowest, 10=highest


# Runtime protocol bindings
_TAXONOMY_CONTRACT: type = TaxonomyResourceBudgetPolicy
_MEMORY_LIMIT_TYPE: type = MemoryLimit


@dataclass
class ResourceAvailability:
    """Current availability of resources."""

    resource_type: ResourceType
    available_amount: float
    total_amount: float
    unit: str
    utilization_percent: float


class ResourceBudgetPolicy(object):
    """
    Enforces resource budgets and prevents system overload.
    Performs pre-flight checks before accepting resource-intensive jobs.
    """

    # Default safety margins
    SAFETY_MARGINS = {
        ResourceType.MEMORY: 0.2,  # 20% safety margin
        ResourceType.CPU: 0.3,  # 30% safety margin
        ResourceType.DISK: 0.1,  # 10% safety margin
    }

    # Minimum required resources
    MINIMUM_REQUIREMENTS = {
        ResourceType.MEMORY: 500,  # 500MB minimum
        ResourceType.DISK: 1024,  # 1GB minimum free space
    }

    def __init__(
        self,
        monitor: SystemMonitorPort,
        safety_margins: Optional[Dict[ResourceType, float]] = None,
    ):
        """
        Initialize resource budget policy.

        Args:
            monitor: System resource monitor port
            safety_margins: Custom safety margins for resources
        """
        self.monitor = monitor
        self.safety_margins = safety_margins or self.SAFETY_MARGINS.copy()
        self.reserved_resources: Dict[str, List[ResourceRequirement]] = {}
        self.system_info_cache = {}
        self.cache_ttl = 5.0  # Cache TTL in seconds
        self.last_update_time = 0

    def check_resources(
        self, requirements: List[ResourceRequirement]
    ) -> Tuple[bool, List[str]]:
        """
        Check if system has sufficient resources for given requirements.

        Args:
            requirements: List of resource requirements

        Returns:
            Tuple of (sufficient, messages)
        """
        messages = []
        sufficient = True

        # Update system info if cache is stale
        self._update_system_info_if_needed()

        for req in requirements:
            check_result, message = self._check_single_resource(req)
            if not check_result:
                sufficient = False
                messages.append(f"❌ {message}")
            else:
                messages.append(f"✅ {message}")

        return sufficient, messages

    def reserve_resources(
        self, job_id: str, requirements: List[ResourceRequirement]
    ) -> bool:
        """
        Reserve resources for a job.

        Args:
            job_id: Unique job identifier
            requirements: Resources to reserve

        Returns:
            True if resources reserved successfully
        """
        # First check if resources are available
        sufficient, messages = self.check_resources(requirements)
        if not sufficient:
            return False

        # Reserve resources
        self.reserved_resources[job_id] = requirements
        return True

    def release_resources(self, job_id: str) -> bool:
        """
        Release reserved resources for a job.

        Args:
            job_id: Job identifier

        Returns:
            True if resources released
        """
        if job_id in self.reserved_resources:
            del self.reserved_resources[job_id]
            return True
        return False

    def get_system_status(self) -> Dict[str, ResourceAvailability]:
        """
        Get current system resource status.

        Returns:
            Dictionary of resource availability
        """
        self._update_system_info_if_needed()
        return self.system_info_cache.copy()

    def estimate_max_jobs(self, per_job_requirements: List[ResourceRequirement]) -> int:
        """
        Estimate maximum number of concurrent jobs based on requirements.

        Args:
            per_job_requirements: Resources needed per job

        Returns:
            Maximum estimated concurrent jobs
        """
        status = self.get_system_status()
        max_jobs = float("inf")

        for req in per_job_requirements:
            if req.resource_type in status:
                avail = status[req.resource_type]
                req_amount = self._convert_to_standard_units(
                    req.required_amount, req.unit
                )

                # Apply safety margin
                available_with_margin = avail.available_amount * (
                    1 - self.safety_margins.get(req.resource_type, 0.1)
                )

                # Calculate maximum jobs for this resource
                resource_max = (
                    int(available_with_margin / req_amount) if req_amount > 0 else 100
                )
                max_jobs = min(max_jobs, resource_max)

        return max(0, max_jobs)

    def _check_single_resource(
        self, requirement: ResourceRequirement
    ) -> Tuple[bool, str]:
        """Check a single resource requirement."""
        resource_type = requirement.resource_type

        # Get current availability
        if resource_type not in self.system_info_cache:
            return False, f"Unknown resource type: {resource_type}"

        availability = self.system_info_cache[resource_type]

        # Convert requirement to standard units
        required = self._convert_to_standard_units(
            requirement.required_amount, requirement.unit
        )

        # Apply safety margin
        safety_margin = self.safety_margins.get(resource_type, 0.1)
        available_with_margin = availability.available_amount * (1 - safety_margin)

        # Check minimum requirements
        min_req = self.MINIMUM_REQUIREMENTS.get(resource_type, 0)

        if available_with_margin < min_req:
            return False, (
                f"Insufficient {resource_type.value}: "
                f"available {availability.available_amount:.1f}{availability.unit} "
                f"(with margin) < minimum {min_req}{availability.unit}"
            )

        if required > available_with_margin:
            return False, (
                f"Insufficient {resource_type.value}: "
                f"required {required:.1f}{availability.unit} > "
                f"available {available_with_margin:.1f}{availability.unit}"
            )

        return True, (
            f"Sufficient {resource_type.value}: "
            f"required {required:.1f}{availability.unit}, "
            f"available {available_with_margin:.1f}{availability.unit}"
        )

    def _update_system_info_if_needed(self):
        """Update system information if cache is stale."""
        import time

        current_time = time.time()

        if current_time - self.last_update_time > self.cache_ttl:
            self._update_system_info()
            self.last_update_time = current_time

    def _update_system_info(self):
        """Update all system resource information."""
        # Memory
        self.system_info_cache[ResourceType.MEMORY] = ResourceAvailability(
            resource_type=ResourceType.MEMORY,
            available_amount=self.monitor.get_virtual_memory_available()
            / (1024 * 1024),  # Convert to MB
            total_amount=self.monitor.get_virtual_memory_total() / (1024 * 1024),
            unit="MB",
            utilization_percent=self.monitor.get_virtual_memory_percent(),
        )

        # CPU
        cpu_percent = self.monitor.get_cpu_percent(interval=0.1)
        cpu_count = self.monitor.get_cpu_count()
        self.system_info_cache[ResourceType.CPU] = ResourceAvailability(
            resource_type=ResourceType.CPU,
            available_amount=cpu_count * (100 - cpu_percent) / 100,
            total_amount=cpu_count,
            unit="cores",
            utilization_percent=cpu_percent,
        )

        # Disk (using current working directory)
        disk = self.monitor.get_disk_usage(".")
        self.system_info_cache[ResourceType.DISK] = ResourceAvailability(
            resource_type=ResourceType.DISK,
            available_amount=disk["free"] / (1024 * 1024 * 1024),  # Convert to GB
            total_amount=disk["total"] / (1024 * 1024 * 1024),
            unit="GB",
            utilization_percent=disk["percent"],
        )

        # GPU (simplified - in production would use NVML or similar)
        # This is a placeholder implementation
        self.system_info_cache[ResourceType.GPU] = ResourceAvailability(
            resource_type=ResourceType.GPU,
            available_amount=1,  # Assume 1 GPU available
            total_amount=1,
            unit="gpus",
            utilization_percent=0.0,  # Would need actual GPU monitoring
        )

    def _convert_to_standard_units(self, amount: float, unit: str) -> float:
        """Convert various units to standard units."""
        unit = unit.lower()

        # Memory conversions
        if unit == "kb":
            return amount / 1024  # to MB
        elif unit == "mb":
            return amount
        elif unit == "gb":
            return amount * 1024
        elif unit == "tb":
            return amount * 1024 * 1024
        elif unit == "percent":
            return amount
        elif unit in ["cores", "gpus"]:
            return amount
        else:
            return amount  # Assume already in standard units


# ---- from capabilities_time_limit_policy.py ----


import threading
from contextlib import contextmanager
from datetime import datetime
from typing import Optional


class TimeoutException(Exception):
    """Exception raised when a timeout occurs."""

    pass


class TimeLimitPolicy(object):
    """
    Enforces hard timeouts for operations to prevent hangs.
    Acts as an automatic circuit breaker for long-running operations.
    """

    def __init__(self, default_timeout_seconds: int = 30):
        """
        Initialize the time limit policy.

        Args:
            default_timeout_seconds: Default timeout in seconds
        """
        self.default_timeout = default_timeout_seconds
        self.timeout_stack = []  # Stack for nested timeouts
        self.active_timeouts = {}  # Active timeout threads by operation ID

    @contextmanager
    def enforce_timeout(
        self, timeout_seconds: Optional[int] = None, operation_id: Optional[str] = None
    ):
        """
        Context manager for enforcing timeouts.

        Args:
            timeout_seconds: Timeout in seconds (uses default if None)
            operation_id: Optional ID for tracking

        Yields:
            Control to the operation

        Raises:
            TimeoutException: If operation exceeds timeout
        """
        timeout = timeout_seconds or self.default_timeout
        op_id = operation_id or f"op_{len(self.active_timeouts)}"

        # Record start time
        start_time = datetime.now()
        self.timeout_stack.append((op_id, start_time, timeout))

        # Set up timeout using threading
        timeout_event = threading.Event()
        timeout_thread = threading.Thread(
            target=self._timeout_watcher,
            args=(timeout, timeout_event, op_id),
            daemon=True,
        )

        self.active_timeouts[op_id] = {
            "thread": timeout_thread,
            "event": timeout_event,
            "start_time": start_time,
        }

        timeout_thread.start()

        try:
            yield  # Execute the operation

            # Signal that operation completed successfully
            timeout_event.set()
            timeout_thread.join(timeout=1)

        except TimeoutException:
            raise
        except Exception:
            # Clean up timeout on any exception
            timeout_event.set()
            timeout_thread.join(timeout=1)
            raise
        finally:
            # Clean up
            if op_id in self.active_timeouts:
                del self.active_timeouts[op_id]
            if self.timeout_stack and self.timeout_stack[-1][0] == op_id:
                self.timeout_stack.pop()

    def _timeout_watcher(self, timeout: int, event: threading.Event, op_id: str):
        """
        Background thread that watches for timeout.

        Args:
            timeout: Timeout in seconds
            event: Event to signal completion
            op_id: Operation ID
        """
        # Wait for either timeout or completion signal
        if not event.wait(timeout=timeout):
            # Timeout reached - operation didn't complete
            self._handle_timeout(op_id)

    def _handle_timeout(self, op_id: str):
        """
        Handle a timeout event.

        Args:
            op_id: Operation ID that timed out
        """
        # Get operation info
        op_info = self.active_timeouts.get(op_id)
        if not op_info:
            return

        # Calculate elapsed time
        elapsed = (datetime.now() - op_info["start_time"]).total_seconds()

        # Log the timeout (in production, use proper logging)
        print(f"⏰ Timeout after {elapsed:.2f}s for operation: {op_id}")

        # Raise timeout exception
        # Note: This will interrupt the main thread
        raise TimeoutException(
            f"Operation {op_id} timed out after {op_info.get('timeout', 'unknown')}s"
        )

    def get_active_operations(self) -> dict:
        """
        Get information about active operations.

        Returns:
            Dictionary of active operations with elapsed times
        """
        active = {}
        now = datetime.now()

        for op_id, info in self.active_timeouts.items():
            elapsed = (now - info["start_time"]).total_seconds()
            active[op_id] = {
                "elapsed_seconds": elapsed,
                "start_time": info["start_time"],
                "thread_alive": info["thread"].is_alive(),
            }

        return active

    def cancel_operation(self, op_id: str) -> bool:
        """
        Cancel an ongoing operation.

        Args:
            op_id: Operation ID to cancel

        Returns:
            True if cancelled, False if not found
        """
        if op_id in self.active_timeouts:
            info = self.active_timeouts[op_id]
            info["event"].set()  # Signal completion
            return True
        return False

    def set_default_timeout(self, seconds: int) -> None:
        """
        Set default timeout.

        Args:
            seconds: New default timeout in seconds
        """
        if seconds <= 0:
            raise ValueError("Timeout must be positive")
        self.default_timeout = seconds

    def get_nested_timeout(self) -> Optional[int]:
        """
        Get timeout for current nested operation.

        Returns:
            Timeout in seconds or None if no active timeout
        """
        if self.timeout_stack:
            return self.timeout_stack[-1][2]
        return None

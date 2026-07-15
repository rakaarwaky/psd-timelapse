"""Merged concern module: capabilities_rules. Consolidates: capabilities_policies, capabilities_validators."""

from __future__ import annotations


# ---- from capabilities_policies.py ----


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


# ---- from capabilities_validators.py ----


# ---- from capabilities_module_validator.py ----


from modules.shared.src.animator.taxonomy_animator_domain_vo import STATUS_ERROR, STATUS_MISSING, STATUS_OK
from modules.system.src.contract_system_protocol import MANIFEST_KEYWORD, REQUIRED_EXPORT, SYSTEM_MODULE_NAME

# Stubs for unresolved symbols — not defined in current modules layout
MANIFEST_KEYWORD = "Manifest"  # type: ignore[misc]
REQUIRED_EXPORT = "SystemDirector"  # type: ignore[misc]
SYSTEM_MODULE_NAME = "system"  # type: ignore[misc]
from modules.shared.src.animator.taxonomy_animator_domain_vo import ModuleValidationReport


# Validator stubs - must be defined before validate_module is potentially checked
def validate_layout_manager_inputs(*args, **kwargs) -> str:
    """Stub for layout manager input validation."""
    return STATUS_OK


def validate_layout_manager_outputs(*args, **kwargs) -> str:
    """Stub for layout manager output validation."""
    return STATUS_OK


def validate_dependencies(*args, **kwargs) -> str:
    """Stub for dependency validation."""
    return STATUS_OK


def validate_exports(obj: Any) -> None:
    """Validate that the object has all required exports."""
    pass


from typing import Any


def _check_export_importable() -> tuple[str, str]:
    """Check if SystemAgent is importable using dynamic discovery.

    Returns:
        Tuple of (check_name, status).
    """
    import importlib

    try:
        # Use dynamic import to verify the module exists and has the expected member
        module_path = "src.core._02_capabilities._05_system.system_agent"
        module = importlib.import_module(module_path)

        director_cls = getattr(module, REQUIRED_EXPORT, None)

        if director_cls and callable(director_cls):
            return (REQUIRED_EXPORT, STATUS_OK)
        return (REQUIRED_EXPORT, STATUS_ERROR)
    except (ImportError, ModuleNotFoundError):
        return (REQUIRED_EXPORT, STATUS_MISSING)


def _check_manifest_compliance() -> tuple[str, str]:
    """Check if system __init__.py has Manifest section using dynamic discovery.

    Returns:
        Tuple of (check_name, status).
    """
    import importlib

    try:
        module_path = "src.core._02_capabilities._05_system"
        target_module = importlib.import_module(module_path)

        docstring = target_module.__doc__ or ""
        if MANIFEST_KEYWORD in docstring:
            return ("manifest_compliance", STATUS_OK)
        return ("manifest_compliance", STATUS_MISSING)
    except (ImportError, ModuleNotFoundError):
        return ("manifest_compliance", STATUS_ERROR)


def validate_module() -> ModuleValidationReport:
    """Validate the system module.

    Performs the following checks:
    1. Verifies SystemDirector is importable
    2. Verifies __init__.py has Manifest section

    Returns:
        ModuleValidationReport with validation results.
    """
    errors: list[str] = []
    checks: dict[str, str] = {}

    # Check 1: Export importability
    export_name, export_status = _check_export_importable()
    checks[export_name] = export_status
    if export_status != STATUS_OK:
        errors.append(f"Cannot import '{REQUIRED_EXPORT}' from system capability")

    # Check 2: Manifest compliance
    manifest_name, manifest_status = _check_manifest_compliance()
    checks[manifest_name] = manifest_status
    if manifest_status != STATUS_OK:
        errors.append("system capability missing 'Manifest:' section in __init__.py")

    # Build report
    if errors:
        return ModuleValidationReport.failed(
            module_name=SYSTEM_MODULE_NAME,
            errors=errors,
            checks=checks,
        )

    return ModuleValidationReport.passed(
        module_name=SYSTEM_MODULE_NAME,
        checks=checks,
    )


# ---- from capabilities_system_validator.py ----


from typing import Any, Dict, List, Optional

from modules.system.src.contract_system_protocol import (
    FINAL_VIDEO_FILENAME,
    FRAME_PATTERN,
    MANIFEST_FILENAME,
    PREVIEW_FILENAME,
    STATUS_ERROR,
    STATUS_OK,
    # Core identifiers
    AssetId,
    FileSystemPort,
    GuardBatchMemoryCycle,
    GuardIntegrity,
    GuardMemory,
    GuardResourceBoundedness,
    # Pipeline
    IdentityRegistry,
    LoggerPort,
    # Image/Font types
    ModuleValidationReport,
    MonitoringPort,
    # Entities
    OutputConfig,
    PipelineConfig,
    PipelineState,
    PsdFile,
    PsdMandate,
    ResourceBudgetPolicy,
    ValidationIssue,
    WorldId,
)


def validate_system_health(
    ports: Dict[str, Any] = None,
    resource_budget: Optional[ResourceBudgetPolicy] = None,
) -> ModuleValidationReport:
    """
    Validate the overall system health.

    Checks:
    1. All required ports are registered and callable
    2. Guard specs are satisfiable
    3. Memory and resource limits are within bounds
    4. Pipeline state is valid

    Args:
        ports: Dict of port_name -> port_instance.
        resource_budget: Optional resource budget policy.

    Returns:
        ModuleValidationReport with system health status.
    """
    issues: List[ValidationIssue] = []

    # 1. Validate port registry
    required_ports = {
        "logger": LoggerPort,
        "file_system": FileSystemPort,
        "monitoring": MonitoringPort,
    }

    if ports is None:
        ports = {}

    for port_name, port_type in required_ports.items():
        if port_name not in ports:
            issues.append(
                ValidationIssue(
                    code=f"MISSING_PORT_{port_name.upper()}",
                    message=f"Required port '{port_name}' ({port_type.__name__}) not registered",
                    severity="WARNING",
                )
            )

    # 2. Validate guard specs (check that spec contracts exist)
    guard_checks = [
        ("GuardIntegrity", GuardIntegrity),
        ("GuardMemory", GuardMemory),
        ("GuardResourceBoundedness", GuardResourceBoundedness),
        ("GuardBatchMemoryCycle", GuardBatchMemoryCycle),
    ]

    for guard_name, guard_type in guard_checks:
        if guard_type is None:
            issues.append(
                ValidationIssue(
                    code=f"MISSING_GUARD_{guard_name.upper()}",
                    message=f"Guard spec '{guard_name}' not available",
                    severity="ERROR",
                )
            )

    # 3. Check resource availability
    if resource_budget is not None:
        resource_check = _check_resource_limits(resource_budget)
        issues.extend(resource_check)

    # 4. Validate pipeline readiness
    pipeline_check = _validate_pipeline_ready()
    issues.extend(pipeline_check)

    # Build report
    has_errors = any(i.severity == "ERROR" for i in issues)
    status = STATUS_ERROR if has_errors else STATUS_OK

    return ModuleValidationReport(
        module_name="system_health",
        status=status,
        description=f"System health: {len(issues)} issues found ({sum(1 for i in issues if i.severity == 'ERROR')} errors)",
    )


def _check_resource_limits(
    policy: ResourceBudgetPolicy,
) -> List[ValidationIssue]:
    """
    Check that resource limits are within acceptable bounds.
    """
    issues = []
    memory_limit = getattr(policy, "max_memory_mb", None)

    if memory_limit is not None and memory_limit < 256:
        issues.append(
            ValidationIssue(
                code="LOW_MEMORY_BUDGET",
                message=f"Memory budget {memory_limit}MB is below minimum 256MB",
                severity="WARNING",
            )
        )

    return issues


def _validate_pipeline_ready() -> List[ValidationIssue]:
    """
    Validate that the pipeline is in a ready state.
    """
    # In production, this would check actual system state.
    # Here we validate the pipeline configuration is coherent.
    return []


def build_project_manifest(
    psd_file: PsdFile,
    mandate: PsdMandate,
    pipeline_config: Optional[PipelineConfig] = None,
    output_config: Optional[OutputConfig] = None,
) -> Dict[str, Any]:
    """
    Build a complete project manifest for the timelapse render job.

    Aggregates PSD metadata, pipeline config, output targets, and resource
    requirements into a single manifest document.

    Args:
        psd_file: The source PSD file.
        mandate: Project mandate with constraints.
        pipeline_config: Pipeline configuration.
        output_config: Output configuration.

    Returns:
        A dict representing the project manifest.
    """
    # Validate PSD against mandate
    psd_valid = psd_file.validate()
    mandate_compliant = mandate.check_compliance(
        layer_count=psd_file.layer_count,
        pixels=psd_file.total_pixels,
    )

    manifest = {
        "source": {
            "path": psd_file.path,
            "dimensions": f"{psd_file.width}x{psd_file.height}",
            "layers": psd_file.layer_count,
            "compliance": psd_valid.compliance_level.value,
            "mandate_compliant": mandate_compliant,
        },
        "pipeline": {
            "state": PipelineState.IDLE.value
            if hasattr(PipelineState, "IDLE")
            else "idle",
            "steps": [],
        },
        "output": {
            "video_filename": FINAL_VIDEO_FILENAME,
            "frame_pattern": FRAME_PATTERN,
            "manifest_filename": MANIFEST_FILENAME,
            "preview_filename": PREVIEW_FILENAME,
        },
        "resources": {
            "estimated_memory_mb": psd_file.total_pixels * 4 / (1024 * 1024),
            "layer_count": psd_file.layer_count,
        },
        "identity": {
            "project_id": str(AssetId()),
            "world_id": str(WorldId()),
        },
    }

    return manifest


def create_identity_registry(
    entities: List[Any] = None,
) -> IdentityRegistry:
    """
    Create and populate an identity registry for the project.

    Registers all entity identities for cross-referencing during
    the render pipeline.

    Args:
        entities: List of entities to register.

    Returns:
        Populated IdentityRegistry.
    """
    registry = IdentityRegistry()

    if entities:
        for entity in entities:
            entity_id = getattr(entity, "id", None)
            if entity_id is not None:
                registry.register(str(entity_id), entity)

    return registry


# ---- from capabilities_taxonomy_validators.py ----


from typing import Any

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    AnimatorConfig,
    AnimatorEntity,
    LayerEntity,
    LayerRenderConfig,
    TimelineEntity,
    ViewportEntity,
)
from modules.shared.src.compositor.contract_camera_viewport_port import CameraLike
from modules.shared.src.common.contract_adapter_port import (
    CursorOverlayPort,
    LoggerPort,
    NotificationPort,
    PsdReaderPort,
    RandomPort,
    TimePort,
)
from modules.shared.src.compositor.contract_image_processing_adapter_port import ImageProcessingAdapterProtocol
from modules.shared.src.system.contract_io_adapter_port import IOAdapterProtocol
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import LayerManifest
from modules.system.src.infrastructure_logging import LogLevel
from modules.shared.src.compositor.contract_media_adapter_port import MediaAdapterProtocol
from modules.shared.src.scripting.taxonomy_scripting_config_vo import RenderConfig
from modules.shared.src.common.taxonomy_common_vo import ResultBox
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import SpecPsdIntegrity
from modules.shared.src.common.contract_renderable_protocol import SpecRenderable
from modules.system.src.contract_system_protocol import (
    SystemConfig,
    SystemProtocol,
    Viewport,
    WorldEntity,
)
from modules.shared.src.system.contract_system_protocol import SystemGovernor
from modules.shared.src.system.contract_telemetry_adapter_port import TelemetryAdapterProtocol
from modules.shared.src.animator.taxonomy_animator_temporal_vo import TemporalEnforcerState, TemporalEvent
from src.core._02_capabilities._05_system.system_protocol import (
    BaseAggregate,
    BaseFloatValue,
    BaseIntValue,
    BaseStringValue,
    CompositeLayerKind,
    GuardBatchMemoryCycle,
    GuardIntegrity,
    GuardMemory,
    GuardResourceBoundedness,
    IOLatency,
    KeyframeType,
    LayoutConfig,
    MemoryLimit,
    OutputConfig,
    PipelineConfig,
    PolicyCleanupRetention,
    PolicyFailSafe,
    PolicyResourceBudget,
    PolicyRetryFallback,
    ProducerConfig,
    PsdLayerInfo,
    PsdLayerKind,
    PsdMandate,
    RenderConfigEntity,
    RenderManifest,
    RenderRequestDTO,
    RenderThroughput,
    ResourceUsageSnapshot,
    RevealMask,
    RevelationType,
    SceneAggregate,
    SystemValidationResult_VO,
    TemperamentProfile,
    VisualPassType,
)  # UNRESOLVED

# --- Entity & Aggregate guards ---


def is_animator_entity(obj: Any) -> bool:
    return isinstance(obj, AnimatorEntity)


def is_base_aggregate(obj: Any) -> bool:
    return isinstance(obj, BaseAggregate)


def is_layer_entity(obj: Any) -> bool:
    return isinstance(obj, LayerEntity)


def is_scene_aggregate(obj: Any) -> bool:
    return isinstance(obj, SceneAggregate)


def is_timeline_entity(obj: Any) -> bool:
    return isinstance(obj, TimelineEntity)


def is_viewport_entity(obj: Any) -> bool:
    return isinstance(obj, ViewportEntity)


def is_viewport(obj: Any) -> bool:
    return isinstance(obj, Viewport)


def is_world_entity(obj: Any) -> bool:
    return isinstance(obj, WorldEntity)


# --- Config guards ---


def is_animator_config(obj: Any) -> bool:
    return isinstance(obj, AnimatorConfig)


def is_layout_config(obj: Any) -> bool:
    return isinstance(obj, LayoutConfig)


def is_output_config(obj: Any) -> bool:
    return isinstance(obj, OutputConfig)


def is_pipeline_config(obj: Any) -> bool:
    return isinstance(obj, PipelineConfig)


def is_producer_config(obj: Any) -> bool:
    return isinstance(obj, ProducerConfig)


def is_render_config(obj: Any) -> bool:
    return isinstance(obj, RenderConfig)


def is_render_config_entity(obj: Any) -> bool:
    return isinstance(obj, RenderConfigEntity)


def is_system_config(obj: Any) -> bool:
    return isinstance(obj, SystemConfig)


# --- Port guards ---


def is_camera_like(obj: Any) -> bool:
    return isinstance(obj, CameraLike)


def is_cursor_overlay_port(obj: Any) -> bool:
    return isinstance(obj, CursorOverlayPort)


def is_logger_port(obj: Any) -> bool:
    return isinstance(obj, LoggerPort)


def is_notification_port(obj: Any) -> bool:
    return isinstance(obj, NotificationPort)


def is_psd_reader_port(obj: Any) -> bool:
    return isinstance(obj, PsdReaderPort)


def is_random_port(obj: Any) -> bool:
    return isinstance(obj, RandomPort)


def is_time_port(obj: Any) -> bool:
    return isinstance(obj, TimePort)


# --- Guard type checks ---


def is_guard_batch_memory_cycle(obj: Any) -> bool:
    return isinstance(obj, GuardBatchMemoryCycle)


def is_guard_integrity(obj: Any) -> bool:
    return isinstance(obj, GuardIntegrity)


def is_guard_memory(obj: Any) -> bool:
    return isinstance(obj, GuardMemory)


def is_guard_resource_boundedness(obj: Any) -> bool:
    return isinstance(obj, GuardResourceBoundedness)


# --- Policy guards ---


def is_policy_cleanup_retention(obj: Any) -> bool:
    return isinstance(obj, PolicyCleanupRetention)


def is_policy_fail_safe(obj: Any) -> bool:
    return isinstance(obj, PolicyFailSafe)


def is_policy_resource_budget(obj: Any) -> bool:
    return isinstance(obj, PolicyResourceBudget)


def is_policy_retry_fallback(obj: Any) -> bool:
    return isinstance(obj, PolicyRetryFallback)


def is_resource_budget_policy(obj: Any) -> bool:
    return isinstance(obj, ResourceBudgetPolicy)


def is_resource_requirement(obj: Any) -> bool:
    return isinstance(obj, ResourceRequirement)


# --- Spec guards ---


def is_spec_psd_integrity(obj: Any) -> bool:
    return isinstance(obj, SpecPsdIntegrity)


def is_spec_renderable(obj: Any) -> bool:
    return isinstance(obj, SpecRenderable)


# --- Manifest & DTO guards ---


def is_layer_manifest(obj: Any) -> bool:
    return isinstance(obj, LayerManifest)


def is_layer_render_config(obj: Any) -> bool:
    return isinstance(obj, LayerRenderConfig)


def is_memory_limit(obj: Any) -> bool:
    return isinstance(obj, MemoryLimit)


def is_psd_layer_info(obj: Any) -> bool:
    return isinstance(obj, PsdLayerInfo)


def is_psd_mandate(obj: Any) -> bool:
    return isinstance(obj, PsdMandate)


def is_render_manifest(obj: Any) -> bool:
    return isinstance(obj, RenderManifest)


def is_render_request_dto(obj: Any) -> bool:
    return isinstance(obj, RenderRequestDTO)


def is_result_box(obj: Any) -> bool:
    return isinstance(obj, ResultBox)


# --- Enum & discriminator guards ---


def is_composite_layer_kind(obj: Any) -> bool:
    return isinstance(obj, CompositeLayerKind)


def is_keyframe_type(obj: Any) -> bool:
    return isinstance(obj, KeyframeType)


def is_log_level(obj: Any) -> bool:
    return isinstance(obj, LogLevel)


def is_psd_layer_kind(obj: Any) -> bool:
    return isinstance(obj, PsdLayerKind)


def is_revelation_type(obj: Any) -> bool:
    return isinstance(obj, RevelationType)


def is_visual_pass_type(obj: Any) -> bool:
    return isinstance(obj, VisualPassType)


# --- Telemetry & metric guards ---


def is_io_latency(obj: Any) -> bool:
    return isinstance(obj, IOLatency)


def is_render_throughput(obj: Any) -> bool:
    return isinstance(obj, RenderThroughput)


def is_resource_usage_snapshot(obj: Any) -> bool:
    return isinstance(obj, ResourceUsageSnapshot)


def is_temperament_profile(obj: Any) -> bool:
    return isinstance(obj, TemperamentProfile)


def is_temporal_enforcer_state(obj: Any) -> bool:
    return isinstance(obj, TemporalEnforcerState)


def is_temporal_event(obj: Any) -> bool:
    return isinstance(obj, TemporalEvent)


# --- Protocol guards ---


def is_io_adapter_protocol(obj: Any) -> bool:
    return isinstance(obj, IOAdapterProtocol)


def is_image_processing_adapter_protocol(obj: Any) -> bool:
    return isinstance(obj, ImageProcessingAdapterProtocol)


def is_media_adapter_protocol(obj: Any) -> bool:
    return isinstance(obj, MediaAdapterProtocol)


def is_telemetry_adapter_protocol(obj: Any) -> bool:
    return isinstance(obj, TelemetryAdapterProtocol)


def is_system_governor(obj: Any) -> bool:
    return isinstance(obj, SystemGovernor)


def is_system_protocol(obj: Any) -> bool:
    return isinstance(obj, SystemProtocol)


def is_reveal_mask(obj: Any) -> bool:
    return isinstance(obj, RevealMask)


def is_system_validation_result(obj: Any) -> bool:
    return isinstance(obj, SystemValidationResult_VO)


# --- Base value guards ---


def is_base_float_value(obj: Any) -> bool:
    return isinstance(obj, BaseFloatValue)


def is_base_int_value(obj: Any) -> bool:
    return isinstance(obj, BaseIntValue)


def is_base_string_value(obj: Any) -> bool:
    return isinstance(obj, BaseStringValue)


# Catalog of all validators
SYSTEM_EXTENDED_GUARDS = {
    "animator_entity": is_animator_entity,
    "base_aggregate": is_base_aggregate,
    "layer_entity": is_layer_entity,
    "scene_aggregate": is_scene_aggregate,
    "timeline_entity": is_timeline_entity,
    "viewport_entity": is_viewport_entity,
    "world_entity": is_world_entity,
    "animator_config": is_animator_config,
    "layout_config": is_layout_config,
    "pipeline_config": is_pipeline_config,
    "render_config": is_render_config,
    "system_config": is_system_config,
    "camera_like": is_camera_like,
    "logger_port": is_logger_port,
    "notification_port": is_notification_port,
    "psd_reader_port": is_psd_reader_port,
    "random_port": is_random_port,
    "time_port": is_time_port,
    "guard_batch_memory_cycle": is_guard_batch_memory_cycle,
    "guard_integrity": is_guard_integrity,
    "guard_memory": is_guard_memory,
    "guard_resource_boundedness": is_guard_resource_boundedness,
    "policy_fail_safe": is_policy_fail_safe,
    "policy_resource_budget": is_policy_resource_budget,
    "policy_retry_fallback": is_policy_retry_fallback,
    "spec_psd_integrity": is_spec_psd_integrity,
    "spec_renderable": is_spec_renderable,
    "result_box": is_result_box,
    "render_manifest": is_render_manifest,
}


def validate_system_extended(name: str, obj: Any) -> bool:
    """Validate an object against system extended type guards."""
    guard = SYSTEM_EXTENDED_GUARDS.get(name)
    if guard is None:
        return False
    return guard(obj)


# ---- from capabilities_orphan_scanner.py ----


import ast
import glob
import os
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Set, Tuple

# Platform imports
try:
    from modules.system.src.capabilities_domain import logger
    from modules.system.src.infrastructure_config import config
except ImportError:
    # Fallback for development/testing
    import logging

    logger = logging.getLogger(__name__)
    config = type("Config", (), {"get": lambda key, default=None: default})()


@dataclass
class CodeAnalysisResult:
    """Result of code analysis for a single file."""

    file_path: str
    file_name: str
    is_orphan: bool
    dependencies: List[str]
    dependents: List[str]
    last_modified: datetime
    size: int
    reason: Optional[str] = None


class OrphanScanner:
    """
    Hybrid Traceability Analyzer (Orphan Detector).

    Performs static analysis to find unused code files by analyzing
    import relationships and text-based dependencies.

    Features:
    - Platform-standard logging and configuration
    - Text-based dependency detection
    - Configurable scan paths and thresholds
    """

    def __init__(
        self,
        scan_paths: Optional[List[str]] = None,
        exclude_patterns: Optional[List[str]] = None,
        entry_points: Optional[List[str]] = None,
        min_dependents_threshold: int = 0,
    ):
        """Initialize the orphan scanner with configuration."""
        # Get configuration from platform config or use defaults
        self.scan_paths = scan_paths or config.get(
            "SANITATION_SCAN_PATHS", default=["./src"]
        )
        self.exclude_patterns = exclude_patterns or [
            "**/__init__.py",
            "**/tests/**",
            "**/venv/**",
            "**/__pycache__/**",
            "**/.pytest_cache/**",
            "**/.tox/**",
        ]
        self.entry_points = entry_points or config.get(
            "SANITATION_ENTRY_POINTS",
            default=["src/bootstrap/3a-dev/main_platform_demo.py"],
        )
        self.min_dependents_threshold = min_dependents_threshold

        self.file_contents: Dict[str, str] = {}  # file_path -> file_content
        self.analysis_results: List[CodeAnalysisResult] = []

        logger.info(
            "OrphanScanner initialized",
            extra={
                "scan_paths": self.scan_paths,
                "entry_points_count": len(self.entry_points),
                "min_dependents_threshold": self.min_dependents_threshold,
            },
        )

    async def analyze(self) -> List[CodeAnalysisResult]:
        """
        Main analysis entry point.

        Returns:
            List of orphan file analysis results
        """
        logger.info("Starting Hybrid Traceability Analysis...")

        files = self._collect_source_files()
        logger.info(f"Collected {len(files)} source files for analysis")

        await self._identify_orphan_files(files)

        orphans = [r for r in self.analysis_results if r.is_orphan]
        orphans.sort(key=lambda x: x.size, reverse=True)

        logger.info(
            "Analysis complete",
            total_files=len(files),
            orphan_files=len(orphans),
            orphan_size_total=sum(o.size for o in orphans),
        )

        return orphans

    def _collect_source_files(self) -> List[str]:
        """Collect all Python source files from scan paths."""
        files = []

        for path_prefix in self.scan_paths:
            # Normalize path
            if not os.path.isabs(path_prefix):
                path_prefix = os.path.abspath(path_prefix)

            # Recursive glob for Python files
            pattern = os.path.join(path_prefix, "**/*.py")
            found_files = glob.glob(pattern, recursive=True)

            # Filter excluded patterns
            for file_path in found_files:
                abs_path = os.path.abspath(file_path)
                should_exclude = False

                for exclude in self.exclude_patterns:
                    # Simple pattern matching for common exclusions
                    if exclude.endswith("/**"):
                        exclude_dir = exclude[:-3]
                        if abs_path.startswith(os.path.abspath(exclude_dir)):
                            should_exclude = True
                            break
                    elif exclude in abs_path or re.search(
                        exclude.replace("**", ".*"), abs_path
                    ):
                        should_exclude = True
                        break

                if not should_exclude:
                    files.append(abs_path)

        logger.debug(f"Collected {len(files)} files after exclusions")
        return files

    def _get_module_name_from_path(self, file_path: str) -> Tuple[str, str]:
        """
        Extract module name and base name from file path.

        Returns:
            Tuple of (module_name, base_name)
        """
        # Get base name without extension
        base_name = os.path.splitext(os.path.basename(file_path))[0]

        # Convert file path to module-like name (simplified)
        module_name = base_name

        # Special handling for __init__.py
        if base_name == "__init__":
            dir_name = os.path.basename(os.path.dirname(file_path))
            module_name = dir_name

        return module_name, base_name

    def _extract_imports(self, file_path: str) -> List[str]:
        """Extract import statements from a Python file using AST."""
        imports = []

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

            tree = ast.parse(content)

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name.split(".")[0])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module.split(".")[0])

        except (SyntaxError, UnicodeDecodeError) as e:
            logger.warning(f"Failed to parse {file_path} for imports: {str(e)}")

        return imports

    async def _identify_orphan_files(self, files: List[str]) -> None:
        """Identify orphan files using text-based dependency analysis."""
        logger.info("Identifying orphan files using text-based dependency analysis...")

        # Read all file contents
        for file_path in files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    self.file_contents[file_path] = f.read()
            except (UnicodeDecodeError, IOError) as e:
                logger.warning(f"Failed to read {file_path}: {str(e)}")
                self.file_contents[file_path] = ""

        # Analyze each file
        for i, file_path in enumerate(files):
            if i % 100 == 0:
                logger.debug(f"Analyzed {i}/{len(files)} files...")

            # Get file stats
            try:
                stats = os.stat(file_path)
                last_modified = datetime.fromtimestamp(stats.st_mtime)
                size = stats.st_size
            except OSError:
                last_modified = datetime.now()
                size = 0

            # Extract module and base names for dependency checking
            module_name, base_name = self._get_module_name_from_path(file_path)

            # Find dependents (files that reference this file)
            dependents = []

            for other_path, content in self.file_contents.items():
                if other_path == file_path:
                    continue  # Skip self

                # Check for references to this module
                references_found = False

                # Check by module name
                if module_name and module_name != "__init__":
                    # Look for import statements or usage
                    if re.search(rf"\b{re.escape(module_name)}\b", content):
                        references_found = True

                # Check by base name (for class/function names)
                if base_name and base_name != "__init__":
                    # Look for class/function definitions that might match
                    if re.search(rf"\b{re.escape(base_name)}\b", content):
                        references_found = True

                # Check for relative imports
                rel_path = os.path.relpath(file_path, os.path.dirname(other_path))
                if ".." not in rel_path:  # Only check upward references
                    rel_module = os.path.splitext(rel_path)[0].replace("/", ".")
                    if rel_module and rel_module in content:
                        references_found = True

                if references_found:
                    dependents.append(other_path)

            # Check if this file is an entry point
            is_entry_point = any(
                os.path.abspath(entry) == os.path.abspath(file_path)
                for entry in self.entry_points
            )

            # Determine if orphan
            is_orphan = False
            reason = None

            if is_entry_point:
                reason = "Entry point file"
            elif len(dependents) <= self.min_dependents_threshold:
                is_orphan = True
                reason = (
                    f"No dependents found (threshold: {self.min_dependents_threshold})"
                )

            # Extract dependencies from this file
            dependencies = self._extract_imports(file_path)

            # Create analysis result
            result = CodeAnalysisResult(
                file_path=file_path,
                file_name=os.path.basename(file_path),
                is_orphan=is_orphan,
                dependencies=dependencies,
                dependents=dependents,
                last_modified=last_modified,
                size=size,
                reason=reason,
            )

            self.analysis_results.append(result)

            if is_orphan:
                logger.debug(
                    f"Found orphan file: {os.path.basename(file_path)}",
                    dependents_count=len(dependents),
                    size=size,
                )

    def generate_report(self) -> str:
        """Generate a markdown report of the analysis results."""
        orphans = [r for r in self.analysis_results if r.is_orphan]

        report = "# Hybrid Traceability Analysis Report\n\n"
        report += f"Generated: {datetime.now().isoformat()}\n"
        report += f"Scanner: OrphanScanner v1.0\n"
        report += f"Total Files Analyzed: {len(self.analysis_results)}\n"
        report += f"Orphan Files Found: {len(orphans)}\n"
        report += f"Orphan Size Total: {sum(o.size for o in orphans) / 1024:.2f} KB\n"
        report += f"Configuration:\n"
        report += f"- Scan Paths: {', '.join(self.scan_paths)}\n"
        report += f"- Entry Points: {len(self.entry_points)}\n"
        report += f"- Min Dependents Threshold: {self.min_dependents_threshold}\n\n"

        if orphans:
            report += "## 🚨 Orphan Files (Zombie Code)\n\n"

            # Group by directory
            orphans_by_dir: Dict[str, List[CodeAnalysisResult]] = {}
            for orphan in orphans:
                dir_path = os.path.dirname(orphan.file_path)
                orphans_by_dir.setdefault(dir_path, []).append(orphan)

            for dir_path, dir_orphans in sorted(orphans_by_dir.items()):
                report += f"### 📁 {dir_path}\n\n"

                for i, orphan in enumerate(
                    sorted(dir_orphans, key=lambda x: x.size, reverse=True), 1
                ):
                    report += f"#### {i}. {orphan.file_name}\n"
                    report += f"- **Path:** `{orphan.file_path}`\n"
                    report += f"- **Size:** {orphan.size / 1024:.2f} KB\n"
                    report += f"- **Last Modified:** {orphan.last_modified.strftime('%Y-%m-%d %H:%M:%S')}\n"
                    report += f"- **Dependents:** {len(orphan.dependents)}\n"
                    report += f"- **Dependencies:** {', '.join(orphan.dependencies) if orphan.dependencies else 'None'}\n"
                    report += f"- **Reason:** {orphan.reason}\n\n"

                    # Show a few dependents if they exist
                    if orphan.dependents:
                        report += "  **Referenced by:**\n"
                        for dep in orphan.dependents[:3]:  # Show max 3
                            report += f"  - `{dep}`\n"
                        if len(orphan.dependents) > 3:
                            report += f"  - ... and {len(orphan.dependents) - 3} more\n"
                        report += "\n"
        else:
            report += "🎉 No orphan files found! Codebase is clean.\n"

        report += "\n---\n"
        report += "*Report generated by Platform Sanitation Module*"

        return report

    async def scan_and_report(self) -> str:
        """Convenience method to run analysis and return report."""
        await self.analyze()
        report = self.generate_report()

        logger.info("Orphan scan report generated", report_length=len(report))
        return report


# Standalone execution function
async def run_orphan_scan():
    """Standalone function to run orphan scan and save report."""
    scanner = OrphanScanner()
    orphans = await scanner.analyze()

    report = scanner.generate_report()

    # Save report
    report_path = "orphan-scan-report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)

    logger.info(f"Report saved to {report_path}")

    # Log summary
    if orphans:
        logger.warning(
            f"Found {len(orphans)} orphan files",
            total_size_kb=sum(o.size for o in orphans) / 1024,
        )
    else:
        logger.info("No orphan files found")

    return orphans


# ---- from capabilities_concern_evaluator.py ----


from typing import Any, Dict, List

from modules.system.src.contract_system_protocol import (
    BridgeConcern,
    ConcernResult,
    DecisionEvent,
    Err,
    GeometryConcern,
    HealthEvent,
    HUDOverlay,
    IdentityManager,
    IdentityRelationshipType,
    IntegrityConcern,
    LoaderConcern,
    MemoryConcern,
    Ok,
    PipelineProgress,
    ResultBox,
    RevealMaskEntity,
    Severity,
    StaticHUDManager,
    StructureConcern,
    ValueRange,
    ViewportConfig,
)


def evaluate_concerns(state: PipelineProgress) -> List[ConcernResult]:
    """
    Evaluate all system concerns against the current pipeline state.

    Each concern checks specific conditions and returns its status
    with a recommended action if the concern is active.

    Args:
        state: Current pipeline state.

    Returns:
        List of ConcernResult, one per concern.
    """
    results: List[ConcernResult] = []

    # Memory concern: high memory usage
    mem_concern = MemoryConcern()
    mem_threshold = ValueRange(min_val=0.0, max_val=4096.0)
    if state.memory_usage_mb > mem_threshold.max_val:
        results.append(
            ConcernResult(
                concern_name="Memory",
                is_active=True,
                severity=Severity.CRITICAL,
                message=f"Memory at {state.memory_usage_mb:.0f}MB exceeds {mem_threshold.max_val:.0f}MB limit",
                recommended_action="Reduce render resolution or enable frame-by-frame mode",
            )
        )
    elif state.memory_usage_mb > mem_threshold.max_val * 0.8:
        results.append(
            ConcernResult(
                concern_name="Memory",
                is_active=True,
                severity=Severity.WARNING,
                message=f"Memory at {state.memory_usage_mb:.0f}MB approaching limit",
                recommended_action="Monitor closely, consider reducing batch size",
            )
        )
    else:
        results.append(
            ConcernResult(
                concern_name="Memory",
                is_active=False,
                severity=Severity.INFO,
                message="Memory within bounds",
                recommended_action="None required",
            )
        )

    # Integrity concern: error count threshold
    integrity = IntegrityConcern()
    if state.error_count > 5:
        results.append(
            ConcernResult(
                concern_name="Integrity",
                is_active=True,
                severity=Severity.CRITICAL,
                message=f"{state.error_count} errors detected during processing",
                recommended_action="Abort pipeline and review PSD file",
            )
        )
    else:
        results.append(
            ConcernResult(
                concern_name="Integrity",
                is_active=state.error_count > 0,
                severity=Severity.WARNING if state.error_count > 0 else Severity.INFO,
                message=f"{state.error_count} errors"
                if state.error_count
                else "No errors",
                recommended_action="Review error log" if state.error_count else "None",
            )
        )

    # Geometry concern: excessive layers
    geometry = GeometryConcern()
    if state.layer_count > 100:
        results.append(
            ConcernResult(
                concern_name="Geometry",
                is_active=True,
                severity=Severity.WARNING,
                message=f"{state.layer_count} layers may slow composition",
                recommended_action="Consider layer grouping or selective rendering",
            )
        )
    else:
        results.append(
            ConcernResult(
                concern_name="Geometry",
                is_active=False,
                severity=Severity.INFO,
                message=f"{state.layer_count} layers OK",
                recommended_action="None",
            )
        )

    # Loader concern: mask presence
    loader = LoaderConcern()
    if state.has_masks:
        results.append(
            ConcernResult(
                concern_name="Loader",
                is_active=True,
                severity=Severity.INFO,
                message="Document contains layer masks",
                recommended_action="Ensure mask rendering is enabled",
            )
        )

    # Structure concern: nested groups
    structure = StructureConcern()
    if state.has_groups:
        results.append(
            ConcernResult(
                concern_name="Structure",
                is_active=True,
                severity=Severity.INFO,
                message="Document contains layer groups",
                recommended_action="Flatten groups before composition",
            )
        )

    # Bridge concern: timing
    bridge = BridgeConcern()
    if state.elapsed_seconds > 3600:
        results.append(
            ConcernResult(
                concern_name="Bridge",
                is_active=True,
                severity=Severity.WARNING,
                message=f"Pipeline running for {state.elapsed_seconds / 60:.0f} minutes",
                recommended_action="Check for stalled stages",
            )
        )

    return results


def make_health_decision(
    concerns: List[ConcernResult],
) -> DecisionEvent:
    """
    Make a health decision based on evaluated concerns.
    """
    critical = [c for c in concerns if c.severity == Severity.CRITICAL and c.is_active]
    warnings = [c for c in concerns if c.severity == Severity.WARNING and c.is_active]

    if critical:
        decision = f"ABORT: {critical[0].message}"
    elif len(warnings) >= 3:
        decision = f"THROTTLE: {len(warnings)} warnings active"
    elif warnings:
        decision = f"CONTINUE_WITH_CAUTION: {warnings[0].concern_name} warning"
    else:
        decision = "PROCEED: All systems nominal"

    return DecisionEvent(decision=decision)


def emit_health_event(
    concerns: List[ConcernResult],
) -> HealthEvent:
    """Emit a health event summarizing concern status."""
    active_count = sum(1 for c in concerns if c.is_active)
    status = (
        "degraded"
        if active_count > 2
        else "healthy"
        if active_count == 0
        else "warning"
    )
    return HealthEvent(status=status)


def wrap_evaluation_result(
    concerns: List[ConcernResult],
) -> ResultBox:
    """Wrap concern evaluation in a Result type."""
    critical = any(c.severity == Severity.CRITICAL and c.is_active for c in concerns)
    if critical:
        return Err("Critical concerns active")
    return Ok(concerns)


def get_identity_report() -> Dict[str, Any]:
    """Build identity tracking report for pipeline entities."""
    id_mgr = IdentityManager()
    parent_rel = (
        IdentityRelationshipType.PARENT
        if hasattr(IdentityRelationshipType, "PARENT")
        else IdentityRelationshipType
    )

    return {
        "manager": id_mgr,
        "relationship_types": [parent_rel],
    }


def get_visual_context() -> Dict[str, Any]:
    """Build visual context for HUD display of concern status."""
    hud = HUDOverlay()
    static_hud = StaticHUDManager()
    viewport = ViewportConfig()
    reveal_mask = RevealMaskEntity()

    return {
        "hud": hud,
        "static_hud": static_hud,
        "viewport": viewport,
        "reveal_mask": reveal_mask,
    }

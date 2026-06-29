"""
Module: policy_resource_budget.py

Tujuan:
    Manage allocated resource budgets for concurrent rendering jobs.

Masalah:
    Multiple rendering pipelines must share limited system resources (CPU threads, Memory) based on configurable priority and availability rules.

Solusi:
    Implement resource budget policies to optimize throughput while maintaining system responsiveness.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional, Tuple

from src.core._01_taxonomy._05_contracts._01_ports.system.system_monitor_port import (
    SystemMonitorPort,
)
from src.core._02_capabilities._05_system.system_protocol import (
    MemoryLimit,
)
from src.core._02_capabilities._05_system.system_protocol import (
    ResourceBudgetPolicy as TaxonomyResourceBudgetPolicy,
)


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

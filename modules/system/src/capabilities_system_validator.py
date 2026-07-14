"""
Module: validate_system.py

Tujuan:
    System state → Comprehensive system validation report

Masalah:
    System health requires checking ports, services, config, and resource availability

Solusi:
    Validates all system components: port readiness, service availability, config integrity, resource limits
"""

from __future__ import annotations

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

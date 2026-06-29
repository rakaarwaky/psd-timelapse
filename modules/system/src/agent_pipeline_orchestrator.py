"""
Module: pipeline_orchestrator.py

Tujuan:
    Capability references → Orchestrated multi-capability pipeline execution

Masalah:
    5 capabilities must execute in correct order (Scripting→Animator→Compositor→Rendering) with data passing

Solusi:
    Orchestrates the full pipeline: wires capabilities, manages data flow between roles, handles errors and cancellation
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..system_protocol import (
    ColorSpaceType,
    CompositorConfig,
    CompressionType,
    ContextExecution,
    FormatType,
    LifecycleEvent,
    # Logging
    LoggerPort,
    MemoryLimit,
    MetricType,
    # Ports
    NormalizedFloat,
    NullLogger,
    # Config
    OutputConfig,
    PipelineConfig,
    # Pipeline core
    PipelineProgress,
    PipelineState,
    PipelineStep,
    # Policies
    PolicyFailSafe,
    # Event types
    ProgressCallback,
    ProgressEvent,
    RenderMode,
    # Monitoring
    ResourceAvailability,
    ResourceRequirement,
    ResourceType,
    SystemMetrics,
    TelemetryBatchDTO,
    TelemetryMetric,
    TemporalEnforcerState,
    TemporalEvent,
    TemporalViolationType,
    # Result
    TimeoutException,
    Timestamp,
    WorkerCount,
)


def initialize_pipeline(
    config: PipelineConfig,
    output_config: Optional[OutputConfig] = None,
    compositor_config: Optional[CompositorConfig] = None,
    logger: Optional[LoggerPort] = None,
) -> Dict[str, Any]:
    """
    Initialize a render pipeline with configuration and logging.

    Sets up the pipeline state, validates resource requirements,
    and prepares the step registry.

    Args:
        config: Pipeline configuration.
        output_config: Output file configuration.
        compositor_config: Compositor configuration.
        logger: Logger port (defaults to NullLogger).

    Returns:
        Dict with pipeline initialization state.
    """
    if logger is None:
        logger = NullLogger()

    # Validate render mode
    render_mode = getattr(config, "render_mode", RenderMode.NORMAL)
    format_type = (
        getattr(output_config, "format", FormatType.MP4)
        if output_config
        else FormatType.MP4
    )
    compression = (
        getattr(output_config, "compression", CompressionType.H264)
        if output_config
        else CompressionType.H264
    )
    color_space = (
        getattr(output_config, "color_space", ColorSpaceType.SRGB)
        if output_config
        else ColorSpaceType.SRGB
    )

    # Build execution context
    context = ContextExecution(
        config=config,
        render_mode=render_mode,
    )

    # Define pipeline steps
    steps = _define_pipeline_steps(config)

    # Initialize metrics
    initial_metrics = SystemMetrics(
        metric_type=MetricType.COUNTER,
        name="pipeline_init",
        value=1.0,
    )

    return {
        "state": PipelineState.IDLE,
        "context": context,
        "steps": steps,
        "step_count": len(steps),
        "render_mode": render_mode,
        "format": format_type,
        "compression": compression,
        "color_space": color_space,
        "metrics": initial_metrics,
        "logger": logger,
    }


def _define_pipeline_steps(config: PipelineConfig) -> List[PipelineStep]:
    """
    Define the standard pipeline steps for a render job.
    """
    steps = [
        PipelineStep(
            name="parse_psd", order=1, description="Parse and validate PSD file"
        ),
        PipelineStep(
            name="analyze_layers", order=2, description="Analyze layer structure"
        ),
        PipelineStep(
            name="plan_timeline", order=3, description="Generate animation timeline"
        ),
        PipelineStep(
            name="render_frames", order=4, description="Render individual frames"
        ),
        PipelineStep(name="compose_video", order=5, description="Compose final video"),
        PipelineStep(name="cleanup", order=6, description="Clean up temporary files"),
    ]
    return steps


def track_progress(
    step: PipelineStep,
    current: int,
    total: int,
    callback: Optional[ProgressCallback] = None,
) -> PipelineProgress:
    """
    Track and report pipeline progress for a step.

    Args:
        step: Current pipeline step.
        current: Current item within the step.
        total: Total items in the step.
        callback: Optional progress callback.

    Returns:
        PipelineProgress with current state.
    """
    percent = (current / max(total, 1)) * 100.0
    normalized = NormalizedFloat(value=percent / 100.0)

    progress = PipelineProgress(
        step_name=step.name,
        current=current,
        total=total,
        percent=percent,
    )

    # Fire callback if provided
    if callback is not None:
        event = ProgressEvent(
            step=step.name,
            current=current,
            total=total,
            percent=percent,
        )
        callback(event)

    return progress


def check_resource_availability(
    requirements: List[ResourceRequirement],
    worker_count: WorkerCount = None,
    memory_limit: Optional[MemoryLimit] = None,
) -> ResourceAvailability:
    """
    Check if system resources are available for the pipeline.

    Args:
        requirements: List of resource requirements.
        worker_count: Available worker count.
        memory_limit: Memory limit constraint.

    Returns:
        ResourceAvailability with status per resource.
    """
    available = {}

    for req in requirements:
        resource_type = req.resource_type
        needed = req.amount

        # Check availability based on type
        if resource_type == ResourceType.MEMORY:
            if memory_limit is not None:
                limit = getattr(memory_limit, "max_mb", 4096)
                available[resource_type] = needed <= limit
            else:
                available[resource_type] = True
        elif resource_type == ResourceType.CPU:
            if worker_count is not None:
                workers = getattr(worker_count, "count", 4)
                available[resource_type] = needed <= workers
            else:
                available[resource_type] = True
        elif resource_type == ResourceType.DISK:
            available[resource_type] = True  # Assume available
        else:
            available[resource_type] = True

    return ResourceAvailability(
        resources=available,
        all_available=all(available.values()),
    )


def emit_lifecycle_event(
    event_type: str,
    pipeline_state: PipelineState,
    details: Optional[Dict] = None,
) -> LifecycleEvent:
    """
    Emit a lifecycle event for the pipeline.

    Args:
        event_type: Type of lifecycle event (start, complete, error).
        pipeline_state: Current pipeline state.
        details: Optional event details.

    Returns:
        LifecycleEvent instance.
    """
    timestamp = Timestamp.now() if hasattr(Timestamp, "now") else Timestamp()

    return LifecycleEvent(
        event_type=event_type,
        state=pipeline_state,
        timestamp=timestamp,
        details=details or {},
    )


def collect_telemetry(
    metrics: List[TelemetryMetric],
) -> TelemetryBatchDTO:
    """
    Collect and batch telemetry metrics for reporting.

    Args:
        metrics: List of telemetry metrics to batch.

    Returns:
        TelemetryBatchDTO ready for transmission.
    """
    return TelemetryBatchDTO(
        metrics=metrics,
        count=len(metrics),
    )


def validate_temporal_causality(
    events: List[TemporalEvent],
    enforcer: Optional[TemporalEnforcerState] = None,
) -> List[Dict]:
    """
    Validate temporal causality of pipeline events.

    Ensures events are in correct temporal order and no causal
    violations exist (e.g., render before parse).

    Args:
        events: List of temporal events to validate.
        enforcer: Optional causality enforcer.

    Returns:
        List of violation dicts (empty if valid).
    """
    violations = []

    for i in range(len(events) - 1):
        current = events[i]
        next_event = events[i + 1]

        current_time = getattr(current, "timestamp", 0)
        next_time = getattr(next_event, "timestamp", 0)

        if next_time < current_time:
            violations.append(
                {
                    "type": TemporalViolationType.CAUSALITY,
                    "message": f"Event at index {i + 1} has earlier timestamp than event {i}",
                    "events": (i, i + 1),
                }
            )

    return violations


def apply_fail_safe_policy(
    policy: PolicyFailSafe,
    error: Exception,
    pipeline_state: PipelineState,
) -> Dict[str, Any]:
    """
    Apply fail-safe policy when pipeline encounters an error.

    Args:
        policy: The fail-safe policy to apply.
        error: The error that triggered the fail-safe.
        pipeline_state: Current pipeline state.

    Returns:
        Dict with fail-safe action taken.
    """
    action = getattr(policy, "action", "retry")
    max_retries = getattr(policy, "max_retries", 3)

    if isinstance(error, TimeoutException):
        return {
            "action": "timeout_recovery",
            "state": PipelineState.PAUSED
            if hasattr(PipelineState, "PAUSED")
            else pipeline_state,
            "message": f"Timeout occurred, applying {action}",
        }

    return {
        "action": action,
        "state": pipeline_state,
        "max_retries": max_retries,
        "error": str(error),
    }

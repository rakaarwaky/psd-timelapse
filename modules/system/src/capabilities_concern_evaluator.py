"""
Module: concern_evaluator.py

Tujuan:
    Pipeline state → Evaluated concerns with severity and recommended actions

Masalah:
    Pipeline can fail from memory pressure, error accumulation, layer complexity, or integrity violations

Solusi:
    Threshold-based concern checks (memory, errors, complexity, integrity) producing ConcernResults with severity levels and actionable recommendations
"""

from __future__ import annotations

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

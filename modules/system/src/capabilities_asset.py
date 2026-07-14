"""
Module: capabilities_asset.py

Tujuan:
    Consolidated asset concern for the system module — entity façade,
    lifecycle/state tracking, and asset management service.

Masalah:
    Asset responsibilities (entity summarization, state transitions, context
    creation, validation, identity registration, director-profile building,
    render-requirement classification) were split across three files with
    stale import paths. Merged by concern per clean-bloat / AES structure.

Solusi:
    Single capability module importing the canonical asset/identity/config
    contracts from contract_system_protocol.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from modules.system.src.contract_system_protocol import (
    # Asset domain
    AssetContext,
    AssetEntity,
    AssetId,
    AssetMetadata,
    AssetState,
    AssetType,
    AssetValidationResult,
    CameraType,
    # Config
    CompositionOrder,
    DirectorProfile,
    DirectorStyle,
    # Identity
    IdentityRegistry,
    IdentityStatus,
    LayerClassification,
    LayerId,
    LayerKind,
    LayerRenderConfig,
    LayerType,
    NarrativePerspective,
    PersistentIdentity,
    # PSD domain
    PsdFile,
    PsdMandate,
    PsychologicalTiming,
    RenderableRequirements,
    # Entities
    SceneAggregate,
    SimulationMode,
    SpecPsdIntegrity,
    SpecRenderable,
    TemperamentProfile,
    TimelineEntity,
    TimelineId,
    describe_action_types,
    validate_dimensions,
)


# ---------------------------------------------------------------------------
# Asset entity façade
# ---------------------------------------------------------------------------

def asset_to_summary(asset: AssetEntity) -> dict:
    """Konversi AssetEntity ke summary dict ringkas untuk reporting."""
    return {
        "id": str(asset.asset_id),
        "filename": asset.filename,
        "state": asset.state.value,
        "is_loaded": asset.is_loaded,
    }


def is_asset_ready(asset: AssetEntity) -> bool:
    """Cek apakah asset sudah terkonversi dan siap dipakai."""
    return asset.is_loaded and asset.exists


# ---------------------------------------------------------------------------
# Asset state tracking
# ---------------------------------------------------------------------------

def resolve_asset_state(raw: str) -> AssetState:
    """Normalisasi string input ke AssetState enum."""
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return AssetState(normalized.lower())
    except ValueError:
        try:
            return AssetState[normalized]
        except KeyError:
            return next(iter(AssetState))


def is_loaded(state: AssetState) -> bool:
    """Cek apakah asset dalam state loaded."""
    return state.value in ("loaded", "ready", "cached")


def needs_loading(state: AssetState) -> bool:
    """Cek apakah asset perlu dimuat."""
    return state.value in ("unloaded", "pending", "error")


# ---------------------------------------------------------------------------
# Asset management service
# ---------------------------------------------------------------------------

def create_asset_context(
    psd_file: PsdFile,
    mandate: PsdMandate,
) -> AssetContext:
    """Create an asset context for a PSD file."""
    compliant = mandate.check_compliance(
        layer_count=psd_file.layer_count,
        pixels=psd_file.total_pixels,
    )
    valid_dims = validate_dimensions(
        psd_file.width,
        psd_file.height,
        PsdFile.MAX_WIDTH,
        PsdFile.MAX_HEIGHT,
    )
    metadata = AssetMetadata(
        asset_type=AssetType.PSD_FILE,
        name=psd_file.path,
        dimensions=(psd_file.width, psd_file.height),
        layer_count=psd_file.layer_count,
    )
    return AssetContext(
        asset_id=AssetId(),
        metadata=metadata,
        state=AssetState.LOADED if compliant else AssetState.INVALID,
        is_compliant=compliant,
    )


def validate_asset(
    context: AssetContext,
    integrity_spec: Optional[SpecPsdIntegrity] = None,
    renderable_spec: Optional[SpecRenderable] = None,
) -> AssetValidationResult:
    """Validate an asset against integrity and renderability specs."""
    issues = []
    if context.state == AssetState.INVALID:
        issues.append("Asset is in INVALID state")
    if integrity_spec is not None:
        if not _check_integrity(context, integrity_spec):
            issues.append("PSD integrity check failed")
    if renderable_spec is not None:
        if not _check_renderable(context, renderable_spec):
            issues.append("Renderability check failed")
    return AssetValidationResult(
        is_valid=len(issues) == 0,
        issues=issues,
        asset_id=str(context.asset_id),
    )


def _check_integrity(context: AssetContext, spec: SpecPsdIntegrity) -> bool:
    metadata = context.metadata
    layer_count = getattr(metadata, "layer_count", 0)
    return layer_count > 0


def _check_renderable(context: AssetContext, spec: SpecRenderable) -> bool:
    return context.state != AssetState.INVALID


def register_entities(
    registry: IdentityRegistry,
    layers: List[Any],
    timeline: Optional[TimelineEntity] = None,
    scene: Optional[SceneAggregate] = None,
) -> Dict[str, IdentityStatus]:
    """Register all project entities in the identity registry."""
    statuses = {}
    for layer in layers:
        layer_id = LayerId(str(getattr(layer, "id", id(layer))))
        statuses[str(layer_id)] = _register_entity(registry, str(layer_id), layer)
        kind = getattr(layer, "kind", None)
        if kind is not None and isinstance(kind, LayerKind):
            getattr(layer, "layer_type", LayerType.NORMAL)
            LayerClassification.calculate_guess_from_name(getattr(layer, "name", ""))
    if timeline is not None:
        t_id = TimelineId(str(getattr(timeline, "id", "timeline_0")))
        statuses[str(t_id)] = _register_entity(registry, str(t_id), timeline)
    if scene is not None:
        s_id = str(getattr(scene, "id", "scene_0"))
        statuses[s_id] = _register_entity(registry, s_id, scene)
    return statuses


def _register_entity(registry: IdentityRegistry, entity_id: str, entity: Any) -> IdentityStatus:
    try:
        PersistentIdentity(id=entity_id, entity_type=type(entity).__name__)
        registry.register(entity_id, entity)
        return IdentityStatus.ACTIVE
    except Exception:
        return IdentityStatus.INVALID


def build_director_profile(
    style: DirectorStyle = DirectorStyle.BALANCED,
    temperament: Optional[TemperamentProfile] = None,
    perspective: NarrativePerspective = NarrativePerspective.TECHNICAL,
    sim_mode: SimulationMode = SimulationMode.METHODICAL_CONSTRUCTION,
) -> DirectorProfile:
    """Build a director profile for the system."""
    pacing_bias = sim_mode.get_pacing_bias()
    allows_reordering = sim_mode.allows_reordering
    mode_description = sim_mode.describe()
    show_overlays = perspective.features_tool_overlays
    show_code_hints = perspective.features_code_hints
    timing = PsychologicalTiming(
        pacing_bias=pacing_bias,
        pause_probability=0.1 if allows_reordering else 0.0,
    )
    return DirectorProfile(
        style=style,
        temperament=temperament,
        perspective=perspective,
        simulation_mode=sim_mode,
        timing=timing,
        features={
            "tool_overlays": show_overlays,
            "code_hints": show_code_hints,
            "reordering": allows_reordering,
            "description": mode_description,
        },
    )


def describe_system_actions() -> Dict[str, str]:
    """Get descriptions of all available system action types."""
    descriptions = describe_action_types()
    descriptions["validate_psd"] = "Validate PSD file structure and compliance"
    descriptions["build_pipeline"] = "Initialize and configure render pipeline"
    descriptions["register_entities"] = "Register project entities in identity system"
    descriptions["build_profile"] = "Configure director personality and timing"
    return descriptions


def classify_render_requirements(
    layers: List[Any],
    render_config: Optional[LayerRenderConfig] = None,
) -> RenderableRequirements:
    """Classify the rendering requirements for a set of layers."""
    group_count = 0
    pixel_count = 0
    total_pixels = 0
    for layer in layers:
        kind = getattr(layer, "kind", None)
        if kind == LayerKind.GROUP:
            group_count += 1
        elif kind == LayerKind.PIXEL:
            pixel_count += 1
        bounds = getattr(layer, "bounds", None)
        if bounds:
            total_pixels += getattr(bounds, "width", 0) * getattr(bounds, "height", 0)
    order = CompositionOrder.BOTTOM_TO_TOP
    camera_type = CameraType.STATIC
    if len(layers) > 20:
        camera_type = CameraType.TRACKING
    return RenderableRequirements(
        layer_count=len(layers),
        group_count=group_count,
        pixel_layers=pixel_count,
        total_pixels=total_pixels,
        composition_order=order,
        camera_type=camera_type,
        needs_gpu=total_pixels > 1920 * 1080 * 10,
    )


__all__ = [
    "asset_to_summary",
    "is_asset_ready",
    "resolve_asset_state",
    "is_loaded",
    "needs_loading",
    "create_asset_context",
    "validate_asset",
    "register_entities",
    "build_director_profile",
    "describe_system_actions",
    "classify_render_requirements",
]

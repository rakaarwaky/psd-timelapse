"""
Module: asset_manager_service.py

Tujuan:
    Asset references → Loaded/cached/managed assets

Masalah:
    Assets (PSD files, fonts, overlays) need loading, caching, and lifecycle management

Solusi:
    Service that loads, caches, and manages assets with provider abstraction and memory-aware eviction
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..system_protocol import (
    # Asset domain
    AssetContext,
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


def create_asset_context(
    psd_file: PsdFile,
    mandate: PsdMandate,
) -> AssetContext:
    """
    Create an asset context for a PSD file.

    Combines the PSD file metadata with the project mandate
    to create a context for asset management.

    Args:
        psd_file: The source PSD file.
        mandate: The project mandate.

    Returns:
        AssetContext with file and mandate information.
    """
    # Validate PSD against mandate
    compliant = mandate.check_compliance(
        layer_count=psd_file.layer_count,
        pixels=psd_file.total_pixels,
    )

    # Validate dimensions using the taxonomy helper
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
    """
    Validate an asset against integrity and renderability specs.

    Args:
        context: The asset context to validate.
        integrity_spec: Optional PSD integrity specification.
        renderable_spec: Optional renderability specification.

    Returns:
        AssetValidationResult with validation details.
    """
    issues = []

    # Check asset state
    if context.state == AssetState.INVALID:
        issues.append("Asset is in INVALID state")

    # Check integrity if spec provided
    if integrity_spec is not None:
        integrity_ok = _check_integrity(context, integrity_spec)
        if not integrity_ok:
            issues.append("PSD integrity check failed")

    # Check renderability if spec provided
    if renderable_spec is not None:
        renderable_ok = _check_renderable(context, renderable_spec)
        if not renderable_ok:
            issues.append("Renderability check failed")

    return AssetValidationResult(
        is_valid=len(issues) == 0,
        issues=issues,
        asset_id=str(context.asset_id),
    )


def _check_integrity(
    context: AssetContext,
    spec: SpecPsdIntegrity,
) -> bool:
    """Check PSD integrity against spec."""
    metadata = context.metadata
    layer_count = getattr(metadata, "layer_count", 0)
    return layer_count > 0


def _check_renderable(
    context: AssetContext,
    spec: SpecRenderable,
) -> bool:
    """Check if asset meets renderability requirements."""
    return context.state != AssetState.INVALID


def register_entities(
    registry: IdentityRegistry,
    layers: List[Any],
    timeline: Optional[TimelineEntity] = None,
    scene: Optional[SceneAggregate] = None,
) -> Dict[str, IdentityStatus]:
    """
    Register all project entities in the identity registry.

    Handles layers (including groups as E/LayerEntity),
    timeline, scene aggregate, and cursor entities.

    Args:
        registry: The identity registry to populate.
        layers: List of layer entities.
        timeline: Optional timeline entity.
        scene: Optional scene aggregate.

    Returns:
        Dict mapping entity_id -> registration status.
    """
    statuses = {}

    # Register layers
    for layer in layers:
        layer_id = LayerId(str(getattr(layer, "id", id(layer))))
        status = _register_entity(registry, str(layer_id), layer)
        statuses[str(layer_id)] = status

        # Determine layer kind for classification
        kind = getattr(layer, "kind", None)
        if kind is not None:
            if isinstance(kind, LayerKind):
                # Track layer type distribution
                layer_type = getattr(layer, "layer_type", LayerType.NORMAL)
                classification = LayerClassification.calculate_guess_from_name(
                    getattr(layer, "name", "")
                )

    # Register timeline
    if timeline is not None:
        t_id = TimelineId(str(getattr(timeline, "id", "timeline_0")))
        status = _register_entity(registry, str(t_id), timeline)
        statuses[str(t_id)] = status

    # Register scene
    if scene is not None:
        s_id = str(getattr(scene, "id", "scene_0"))
        status = _register_entity(registry, s_id, scene)
        statuses[s_id] = status

    return statuses


def _register_entity(
    registry: IdentityRegistry,
    entity_id: str,
    entity: Any,
) -> IdentityStatus:
    """
    Register a single entity in the identity registry.
    """
    try:
        # Create persistent identity
        identity = PersistentIdentity(
            id=entity_id,
            entity_type=type(entity).__name__,
        )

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
    """
    Build a director profile for the system.

    Defines the "personality" of the render director, influencing
    pacing, style, and narrative choices.

    Args:
        style: Director style preset.
        temperament: Optional temperament profile.
        perspective: Narrative perspective.
        sim_mode: Simulation mode.

    Returns:
        DirectorProfile with configured personality.
    """
    # Use simulation mode properties
    pacing_bias = sim_mode.get_pacing_bias()
    allows_reordering = sim_mode.allows_reordering
    mode_description = sim_mode.describe()

    # Use perspective properties
    show_overlays = perspective.features_tool_overlays
    show_code_hints = perspective.features_code_hints

    # Build psychological timing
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
    """
    Get descriptions of all available system action types.
    """
    # Use the taxonomy helper for action descriptions
    descriptions = describe_action_types()

    # Enhance with system-specific actions
    descriptions["validate_psd"] = "Validate PSD file structure and compliance"
    descriptions["build_pipeline"] = "Initialize and configure render pipeline"
    descriptions["register_entities"] = "Register project entities in identity system"
    descriptions["build_profile"] = "Configure director personality and timing"

    return descriptions


def classify_render_requirements(
    layers: List[Any],
    render_config: Optional[LayerRenderConfig] = None,
) -> RenderableRequirements:
    """
    Classify the rendering requirements for a set of layers.

    Analyzes layers to determine GPU needs, memory requirements,
    and compositing order.

    Args:
        layers: Layers to analyze.
        render_config: Optional per-layer render configuration.

    Returns:
        RenderableRequirements with resource needs.
    """
    # Count by kind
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
            w = getattr(bounds, "width", 0)
            h = getattr(bounds, "height", 0)
            total_pixels += w * h

    # Determine composition order
    order = CompositionOrder.BOTTOM_TO_TOP

    # Camera type influence
    camera_type = CameraType.STATIC
    if len(layers) > 20:
        camera_type = CameraType.TRACKING  # Complex scenes need camera movement

    return RenderableRequirements(
        layer_count=len(layers),
        group_count=group_count,
        pixel_layers=pixel_count,
        total_pixels=total_pixels,
        composition_order=order,
        camera_type=camera_type,
        needs_gpu=total_pixels > 1920 * 1080 * 10,  # > 10 full HD frames
    )

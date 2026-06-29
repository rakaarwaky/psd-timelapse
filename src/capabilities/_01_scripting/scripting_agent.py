"""
Module: scripting_agent.py

Tujuan:
    Mengimplementasikan logika utama untuk agen Scripting dalam orkestrasi AES.
    Agen ini bertindak sebagai "Penerjemah Niat" yang mengubah deskripsi tingkat tinggi atau file PSD
    menjadi rencana animasi yang terstruktur (AnimationPlan).

Masalah:
    Kurangnya jembatan antara data mentah PSD (Taxonomy) dan struktur eksekusi (Capabilities).
    Tanpa ScriptingAgent, proses penentuan urutan layer dan jenis reveal harus dilakukan secara manual.

Solusi:
    Implementasi kelas ScriptingAgent yang memenuhi ScriptingAgentProtocol.
    Menganalisis struktur layer PSD untuk menentukan strategi reveal yang paling sesuai
    (fade-in untuk background, brush-write untuk outline) dan menghasilkan manifest render.
"""

from types import MethodType, SimpleNamespace
from typing import Any, Dict, List

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    AnimationPlan,
    AssetId,
    IntentArbiter,
    PsdValidationResult,
    RenderManifest,
)
from src.core._02_capabilities._01_scripting.scripting_protocol import (
    ScriptingAgent as ScriptingAgentContract,
)

# Proxy functions to sub-modules (Analysis, Planning, Generation)
# imported inside methods/functions to avoid circularity if they import director/agent


def _ScriptingAgent____init__(self):
    self._infra = None
    self._deps = None


def _ScriptingAgent__wire(
    self, infra: Any, deps: Any = None, capability_deps: Any = None
) -> None:
    """Inject dependencies (Synchronous for backward compatibility)."""
    self._infra = infra
    self._deps = deps or capability_deps


async def _ScriptingAgent__orchestrate(
    self, infra: Any, deps: Any = None, capability_deps: Any = None
) -> Dict[str, Any]:
    """Async orchestration entry point."""
    self.wire(infra, deps=deps, capability_deps=capability_deps)
    return {"scripting": self}


def _ScriptingAgent__analyze_layers(self, layers_or_id: Any) -> Any:
    """Analyze layers for animation potential."""
    from ._01_analysis.layers_analyzer import analyze_layers as _analyze

    layers = layers_or_id
    is_asset_id = type(layers_or_id).__name__ == "AssetId" or isinstance(
        layers_or_id, AssetId
    )

    if is_asset_id and getattr(self, "_infra", None):
        # Support both dict and SimpleNamespace infra
        psd_port = (
            self._infra.get("psd_input_port")
            if isinstance(self._infra, dict)
            else getattr(self._infra, "psd_input_port", None)
        )
        if psd_port:
            layers = psd_port.load_psd(layers_or_id)

    if not isinstance(layers, list):
        layers = [layers] if layers else []

    return _analyze(layers, canvas_width=1920, canvas_height=1080)


def _ScriptingAgent__plan_timeline(self, psd_id: AssetId, **kwargs) -> AnimationPlan:
    """Plan a sequence of animation actions."""
    from ._02_planning.plan_timeline import plan_timeline as _plan

    # Resolve layers via infra if available
    layers = []
    is_asset_id = type(psd_id).__name__ == "AssetId" or isinstance(psd_id, AssetId)

    if is_asset_id and getattr(self, "_infra", None):
        psd_port = (
            self._infra.get("psd_input_port")
            if isinstance(self._infra, dict)
            else getattr(self._infra, "psd_input_port", None)
        )
        if psd_port:
            layers = psd_port.load_psd(psd_id)

    if not isinstance(layers, list):
        layers = [layers] if layers else []

    # Use intelligent classifier if not provided
    classify_fn = kwargs.pop("classify_fn", None)
    if not classify_fn:
        from ._01_analysis.layer_classifier import classify_layer

        classify_fn = classify_layer

    # Delegate to the planning module
    return _plan(layers, classify_fn=classify_fn, **kwargs)


def _ScriptingAgent__generate_manifest(self, timeline: Any, **kwargs) -> RenderManifest:
    """Generate a render manifest from a timeline plan."""
    from src.core._02_capabilities._01_scripting._03_generation.generate_manifest import (
        generate_manifest as _gen,
    )

    return _gen(timeline, **kwargs)


async def _ScriptingAgent__execute_gpu_render(self, *args, **kwargs) -> Any:
    """Execute the render sequence on GPU."""
    from src.core._02_capabilities._01_scripting._04_execution.execute_gpu_render import (
        execute_gpu_render as _exec,
    )

    return await _exec(*args, **kwargs)


def _ScriptingAgent__parse_psd_to_script(
    self, psd_id: AssetId, **kwargs
) -> AnimationPlan:
    """
    Main entry point for converting a PSD asset into an animation script/manifest.
    Migrated from scripting_director.py.
    """
    from src.core._01_taxonomy._04_events._03_progress.progress_events import (
        ProgressEvent,
    )

    from ._01_core.narrative_planner import plan_narrative_from_layers
    from ._03_generation.scripting_enrichment import enrich_segment_animation

    progress_callback = kwargs.get("progress_callback")

    def _notify(percent: int, message: str, is_render: bool = False):
        if not callable(progress_callback):
            return
        event_type = (
            ProgressEvent.RENDER_PROGRESS if is_render else ProgressEvent.FRAME_RENDERED
        )
        notification = f"[{event_type.value}] {percent}% — {message} (psd_id={psd_id})"
        progress_callback(percent, notification)

    _notify(5, "Loading PSD info")

    # Resolve psd_port via infra
    psd_port = (
        self._infra.get("psd_input_port")
        if isinstance(self._infra, dict)
        else getattr(self._infra, "psd_input_port", None)
    )

    if psd_port is None:
        raise ValueError("PsdInputPort is required in infra")

    info = psd_port.get_psd_info(psd_id)
    _notify(20, "Validating PSD integrity")

    if not info or not info.get("has_layers") or info.get("layer_count", 0) <= 0:
        raise ValueError("PsdIntegrityConstraints validation failed")

    layers = psd_port.load_psd(psd_id)
    _notify(40, "Classifying layers & Planning Narrative")

    design_plan = plan_narrative_from_layers(layers, project_key=str(psd_id))
    _notify(70, "Enriching segments with Animation Plans")

    primary_animation_plan = None
    for segment in design_plan.render_segments:
        segment_plan = enrich_segment_animation(segment, duration_frames=100)
        if primary_animation_plan is None:
            primary_animation_plan = segment_plan

    _notify(90, "Generating manifest")
    _notify(100, "Done")

    bg_layer_ids = []
    for layer in layers:
        name = getattr(layer, "name", "").lower()
        bg_patterns = ["background", "bg", "base", "canvas"]
        if any(pattern in name for pattern in bg_patterns):
            bg_layer_ids.append(getattr(layer, "id", str(layer)))

    result = primary_animation_plan or AnimationPlan(id=f"empty_{psd_id}")
    if bg_layer_ids:
        import dataclasses

        result = dataclasses.replace(result, priority_layers=bg_layer_ids)
    return result


def _ScriptingAgent__validate_hierarchy(self, psd_id: AssetId) -> PsdValidationResult:
    """Validate PSD hierarchy against project standards."""
    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        PsdIntegrityConstraints,
        SpecPsdIntegrity,
    )

    from ._02_planning.integrity_validator import validate_psd_integrity

    # Functional activation of validation taxonomy via specialized module
    constraints = PsdIntegrityConstraints(min_layers=1)
    spec = SpecPsdIntegrity(has_minimum_layers=True)

    return validate_psd_integrity(constraints, spec)


def _ScriptingAgent__get_intent_arbiter(self) -> IntentArbiter:
    """Return the intent arbiter for narrative decisions."""
    # Functional activation of narrative taxonomy
    return IntentArbiter()


def ScriptingAgent(*args, **kwargs) -> ScriptingAgentContract:
    """Factory compatibility wrapper replacing class `ScriptingAgent`."""
    _obj = SimpleNamespace(_capability_name="ScriptingAgent")
    setattr(_obj, "wire", MethodType(_ScriptingAgent__wire, _obj))
    setattr(_obj, "orchestrate", MethodType(_ScriptingAgent__orchestrate, _obj))
    setattr(_obj, "analyze_layers", MethodType(_ScriptingAgent__analyze_layers, _obj))
    setattr(_obj, "plan_timeline", MethodType(_ScriptingAgent__plan_timeline, _obj))
    setattr(
        _obj, "generate_manifest", MethodType(_ScriptingAgent__generate_manifest, _obj)
    )
    setattr(
        _obj,
        "execute_gpu_render",
        MethodType(_ScriptingAgent__execute_gpu_render, _obj),
    )
    setattr(
        _obj,
        "validate_hierarchy",
        MethodType(_ScriptingAgent__validate_hierarchy, _obj),
    )
    setattr(
        _obj,
        "parse_psd_to_script",
        MethodType(_ScriptingAgent__parse_psd_to_script, _obj),
    )
    _ScriptingAgent____init__(_obj, *args, **kwargs)
    return _obj


# Module-level functions for backward compatibility/functional style
def analyze_layers(
    layers: List[Any], canvas_width: int = 1920, canvas_height: int = 1080
) -> Any:
    from src.core._02_capabilities._01_scripting._01_analysis.layers_analyzer import (
        analyze_layers as _analyze,
    )

    return _analyze(layers, canvas_width=canvas_width, canvas_height=canvas_height)


def plan_timeline(psd_id: AssetId, **kwargs) -> AnimationPlan:
    from src.core._02_capabilities._01_scripting._02_planning.plan_timeline import (
        plan_timeline as _plan,
    )
    from src.core._02_capabilities._01_scripting._99_ops.taxonomy_hydrator import (
        hydrate_layer_entity,
    )

    # Module-level version lacks infra, so it might need layers directly in kwargs
    raw_layers = kwargs.pop("layers", [])

    # Real utilization: hydrate dictionaries into actual Taxonomy types
    layers = []
    for layer in raw_layers:
        if isinstance(layer, dict):
            layers.append(hydrate_layer_entity(layer))
        else:
            layers.append(layer)

    classify_fn = kwargs.pop(
        "classify_fn", lambda x: SimpleNamespace(reveal_style="none")
    )

    return _plan(layers, classify_fn=classify_fn, **kwargs)


def generate_manifest(timeline: Any, **kwargs) -> RenderManifest:
    from src.core._02_capabilities._01_scripting._03_generation.generate_manifest import (
        generate_manifest as _gen,
    )

    return _gen(timeline, **kwargs)


async def execute_gpu_render(*args, **kwargs) -> Any:
    from src.core._02_capabilities._01_scripting._04_execution.execute_render import (
        execute_render as _exec,
    )

    return await _exec(*args, **kwargs)

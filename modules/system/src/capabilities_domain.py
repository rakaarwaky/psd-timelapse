"""Merged concern module: capabilities_domain. Consolidates: capabilities_asset, capabilities_manifest, capabilities_render_job."""

from __future__ import annotations


# ---- from capabilities_asset.py ----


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


# ---- from capabilities_manifest.py ----


from dataclasses import replace
from datetime import datetime
from pathlib import Path
from types import MethodType, SimpleNamespace
from typing import Any, Dict, Optional, Type, Union

from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import (
    CompositorManifest,
    LayerManifest,
)
from modules.shared.src.scripting.taxonomy_scripting_config_vo import RenderConfig
from modules.shared.src.system.contract_system_protocol import SystemGovernor
from modules.system.src.contract_system_protocol import (
    ManifestLayer,
    ProjectManifest,
    ProjectStatus,
    SystemProtocol,
)
from modules.system.src.infrastructure_io_service import (
    file_exists,
    read_json as read_json_io,
    write_json as write_json_io,
)


def _domain_file_exists(path: str) -> bool:
    return Path(path).is_file()


def _domain_read_json(path: str) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _domain_write_json(path: str, data: Dict[str, Any], indent: int = 2) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=indent, default=str), encoding="utf-8")

# Symbols dropped during the src->modules migration; provided as lightweight
# placeholders so the type catalog stays self-contained.
class LayoutConfig:
    """Placeholder for the migrated LayoutConfig value object."""


class ProducerConfig:
    """Placeholder for the migrated ProducerConfig value object."""


class RenderManifest:
    """Placeholder for the migrated RenderManifest value object."""


# Manifest and config type catalog
_MANIFEST_TYPES: Dict[str, Type[Any]] = {
    "compositor_manifest": CompositorManifest,
    "layer_manifest": LayerManifest,
    "render_manifest": RenderManifest,
}

_CONFIG_TYPES: Dict[str, Type[Any]] = {
    "layout": LayoutConfig,
    "producer": ProducerConfig,
    "render": RenderConfig,
}

# Governor and protocol references
_GOVERNOR_TYPE: type = SystemGovernor
_PROTOCOL_FACTORY = SystemProtocol


def _ManifestBuilder__get_manifest_type(self, manifest_name: str) -> Type[Any] | None:
    """Get a manifest type by name."""
    return _MANIFEST_TYPES.get(manifest_name)


def _ManifestBuilder__get_config_type(self, config_name: str) -> Type[Any] | None:
    """Get a config type by name."""
    return _CONFIG_TYPES.get(config_name)


def _ManifestBuilder__list_manifest_names(self) -> list[str]:
    """List all registered manifest type names."""
    return sorted(_MANIFEST_TYPES.keys())


def _ManifestBuilder__list_config_names(self) -> list[str]:
    """List all registered config type names."""
    return sorted(_CONFIG_TYPES.keys())


def _ManifestBuilder__get_governor_type(self) -> type:
    """Return the SystemGovernor contract type."""
    return _GOVERNOR_TYPE


def _ManifestBuilder__create_protocol(self) -> Any:
    """Create a SystemProtocol namespace."""
    return _PROTOCOL_FACTORY()


def ManifestBuilder(*args, **kwargs):
    """Factory compatibility wrapper replacing class `ManifestBuilder`."""
    _obj = SimpleNamespace(_capability_name="ManifestBuilder")
    setattr(_obj, "get_manifest_type", MethodType(_ManifestBuilder__get_manifest_type, _obj))
    setattr(_obj, "get_config_type", MethodType(_ManifestBuilder__get_config_type, _obj))
    setattr(_obj, "list_manifest_names", MethodType(_ManifestBuilder__list_manifest_names, _obj))
    setattr(_obj, "list_config_names", MethodType(_ManifestBuilder__list_config_names, _obj))
    setattr(_obj, "get_governor_type", MethodType(_ManifestBuilder__get_governor_type, _obj))
    setattr(_obj, "create_protocol", MethodType(_ManifestBuilder__create_protocol, _obj))
    return _obj


# ============================================================
# Manifest Management Functions
# ============================================================

def create_manifest(
    project_id: str,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
) -> "ProjectManifest":
    """Create a new project manifest."""
    now = datetime.now()
    manifest = ProjectManifest(
        project_id=project_id,
        created_at=now,
        updated_at=now,
        fps=fps,
        width=width,
        height=height,
        status=ProjectStatus.CREATED.value,
        layers=[],
        layer_details={},
        metadata={},
    )
    return manifest


def load_manifest(
    project_id: str, storage_path: Optional[Union[str, Path]] = None
) -> Optional["ProjectManifest"]:
    """Load manifest from storage."""
    root = Path(storage_path) if storage_path else Path("media")
    manifest_path = root / project_id / "manifest.json"

    if not _domain_file_exists(str(manifest_path)):
        return None

    data = _domain_read_json(str(manifest_path))
    return ProjectManifest.from_dict(data)


def save_manifest(
    manifest: "ProjectManifest", storage_path: Optional[Union[str, Path]] = None
) -> Path:
    """Save manifest to storage."""
    root = Path(storage_path) if storage_path else Path("media")
    project_dir = root / manifest.project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = project_dir / "manifest.json"
    _domain_write_json(str(manifest_path), manifest.to_dict())

    return manifest_path


def update_status(
    manifest: "ProjectManifest",
    status: "ProjectStatus",
    error_message: Optional[str] = None,
) -> "ProjectManifest":
    """Update manifest status."""
    updates: Dict[str, Any] = {"status": status.value, "updated_at": datetime.now()}

    if status == ProjectStatus.RUNNING:
        updates["started_at"] = datetime.now().isoformat()
    elif status in (ProjectStatus.COMPLETED, ProjectStatus.FAILED, ProjectStatus.CANCELLED):
        updates["completed_at"] = datetime.now().isoformat()

    if error_message:
        updates["error_message"] = error_message

    return replace(manifest, **updates)


def update_progress(
    manifest: "ProjectManifest",
    completed_frames: int,
) -> "ProjectManifest":
    """Update render progress."""
    updates: Dict[str, Any] = {
        "completed_frames": completed_frames,
        "updated_at": datetime.now(),
    }

    if completed_frames >= manifest.total_frames:
        updates["status"] = ProjectStatus.COMPLETED.value
        updates["completed_at"] = datetime.now().isoformat()

    return replace(manifest, **updates)


def add_layer(
    manifest: "ProjectManifest",
    layer_name: str,
    layer_index: int,
    visible: bool = True,
) -> "ProjectManifest":
    """Add a layer to the manifest."""
    layers = list(manifest.layers)
    if layer_name not in layers:
        layers.append(layer_name)

    layer_details = dict(manifest.layer_details)
    layer_details[layer_name] = ManifestLayer(
        name=layer_name,
        index=layer_index,
        visible=visible,
    )

    return replace(
        manifest,
        layers=layers,
        layer_details=layer_details,
        updated_at=datetime.now(),
    )


def update_layer_status(
    manifest: "ProjectManifest",
    layer_name: str,
    status: str,
    frame_count: Optional[int] = None,
) -> "ProjectManifest":
    """Update layer render status."""
    if layer_name in manifest.layer_details:
        layer = manifest.layer_details[layer_name]
        layer_updates = {"status": status}
        if frame_count is not None:
            layer_updates["frame_count"] = frame_count

        updated_layer = replace(layer, **layer_updates)

        layer_details = dict(manifest.layer_details)
        layer_details[layer_name] = updated_layer

        return replace(manifest, layer_details=layer_details, updated_at=datetime.now())

    return manifest


def get_manifest_summary(manifest: "ProjectManifest") -> Dict[str, Any]:
    """Get manifest summary."""
    return {
        "project_id": manifest.project_id,
        "status": manifest.status,
        "progress": f"{manifest.progress_percent:.1f}%",
        "frames": f"{manifest.completed_frames}/{manifest.total_frames}",
        "duration": f"{manifest.duration_seconds:.2f}s",
        "layers": len(manifest.layers),
        "resolution": f"{manifest.width}x{manifest.height}",
        "fps": manifest.fps,
    }


__all__ = [
    "ManifestBuilder",
    "create_manifest",
    "load_manifest",
    "save_manifest",
    "update_status",
    "update_progress",
    "add_layer",
    "update_layer_status",
    "get_manifest_summary",
    "LayoutConfig",
    "ProducerConfig",
    "RenderManifest",
]


# ---- from capabilities_render_job.py ----


import logging
import os
import tempfile
import time
from typing import Any, Dict, List, Optional

from modules.system.src.contract_system_protocol import (
    STATUS_ERROR,
    STATUS_OK,
    ByteSize,
    CleanupPolicy,
    DomainEvent,
    EngineProgress,
    EventName,
    EventPayload,
    JobState,
    PipelineStatistics,
    PolicyResourceCap,
    RenderJob,
    RenderJobCompletedEvent,
    RenderJobFailedEvent,
    RenderProgressEvent,
    TimeLimitPolicy,
    Uuid,
    ValidationReport,
)
from modules.system.src.contract_system_protocol import JOB_STATE_TRANSITIONS
from typing import Dict, List

# Stub for unresolved symbol — not defined in current modules layout
_JOB_STATE_TRANSITIONS_STUB: Dict["JobState", List["JobState"]] = {}

JOB_STATE_TRANSITIONS = _JOB_STATE_TRANSITIONS_STUB  # type: ignore[assignment]

logger = logging.getLogger(__name__)


# ============================================================
# Render-job lifecycle state machine (tracker)
# ============================================================

# Valid state transitions (taxonomy-sourced)
_TRANSITIONS: Dict[JobState, List[JobState]] = JOB_STATE_TRANSITIONS


def create_job(psd_path: str, total_frames: int) -> RenderJob:
    """Create a new render job for a PSD file."""
    job_id = str(Uuid())
    return RenderJob(
        job_id=job_id,
        psd_path=psd_path,
        total_frames=total_frames,
    )


def transition_job(job: RenderJob, new_state: JobState) -> bool:
    """Transition a job to a new state, enforcing valid transitions."""
    allowed = _TRANSITIONS.get(job.state, [])
    if new_state not in allowed:
        return False

    old_state = job.state
    job.state = new_state

    if new_state == JobState.PROCESSING:
        job.start_time = time.time()
    elif new_state in (JobState.COMPLETE, JobState.FAILED, JobState.CANCELLED):
        if job.start_time > 0:
            job.elapsed_seconds = time.time() - job.start_time

    event = DomainEvent(
        name=EventName(f"render.{new_state.value}"),
        payload=EventPayload(
            {
                "job_id": job.job_id,
                "from": old_state.value,
                "to": new_state.value,
            }
        ),
    )
    job.events.append(event)
    return True


def update_progress(job: RenderJob, frames_rendered: int) -> RenderProgressEvent:
    """Update render progress and emit a progress event."""
    job.frames_rendered = min(frames_rendered, job.total_frames)
    if job.start_time > 0:
        job.elapsed_seconds = time.time() - job.start_time
    return RenderProgressEvent(
        frame=job.frames_rendered,
        total=job.total_frames,
    )


def check_policies(
    job: RenderJob,
    memory_bytes: int = 0,
    max_time_seconds: float = 3600,
    max_memory_bytes: int = 4 * 1024 * 1024 * 1024,
) -> ValidationReport:
    """Check if a running job violates any resource policies."""
    issues = []

    time_policy = TimeLimitPolicy(max_seconds=max_time_seconds)
    if job.elapsed_seconds > time_policy.max_seconds:
        issues.append(
            f"Time limit exceeded: {job.elapsed_seconds:.0f}s > {time_policy.max_seconds}s"
        )

    mem_limit = ByteSize(bytes=max_memory_bytes)
    resource_cap = PolicyResourceCap(max_memory_mb=max_memory_bytes / (1024 * 1024))
    current_mem = ByteSize(bytes=memory_bytes)
    if current_mem.bytes > mem_limit.bytes:
        issues.append(f"Memory limit exceeded: {current_mem.bytes} > {mem_limit.bytes}")

    cleanup = CleanupPolicy(auto_clean=True)
    status = STATUS_ERROR if issues else STATUS_OK
    return ValidationReport(status=status, issues=issues)


def complete_job(job: RenderJob) -> RenderJobCompletedEvent:
    """Mark a job as complete and return completion event."""
    transition_job(job, JobState.COMPLETE)
    job.frames_rendered = job.total_frames
    return RenderJobCompletedEvent(job_id=job.job_id)


def fail_job(job: RenderJob, error: str) -> RenderJobFailedEvent:
    """Mark a job as failed with an error message."""
    job.error_message = error
    transition_job(job, JobState.FAILED)
    return RenderJobFailedEvent(job_id=job.job_id, error=error)


def get_job_statistics(job: RenderJob) -> PipelineStatistics:
    """Get pipeline statistics for the current job."""
    return PipelineStatistics(
        frames_rendered=job.frames_rendered,
        total_frames=job.total_frames,
        elapsed_seconds=job.elapsed_seconds,
    )


def get_job_progress(job: RenderJob) -> EngineProgress:
    """Get engine progress for the current job."""
    return EngineProgress(
        percent=job.progress_percent(),
        stage=job.state.value,
    )


# ============================================================
# Render-job queue processor
# ============================================================

try:
    # Python 3.10+
    anext_compat = anext
except NameError:
    # Python 3.9 fallback
    async def anext_compat(iterator, default=None):
        try:
            return await iterator.__anext__()
        except StopAsyncIteration:
            if default is not None:
                return default
            raise


class RenderJobProcessor:
    """Bridges the queue worker to the capabilities pipeline.

    Injected into QueueWorker as the `processor` callable. Manages the full
    lifecycle of a render job: Upload -> Parse PSD -> Animate -> Composite ->
    Render -> Upload Result -> Update DB.
    """

    def __init__(
        self,
        storage_adapter: Any = None,
        db_session_factory: Any = None,
        scripting_director: Any = None,
        rendering_director: Any = None,
        work_dir: Optional[str] = None,
    ):
        self._storage = storage_adapter
        self._db_factory = db_session_factory
        self._scripting = scripting_director
        self._rendering = rendering_director
        self._work_dir = work_dir or tempfile.mkdtemp(prefix="psd_render_")

        logger.info(f"RenderJobProcessor initialized, work_dir={self._work_dir}")

    async def __call__(self, job_data: Dict[str, Any]) -> Dict[str, Any]:
        job_id = job_data.get("job_id", "unknown")
        project_id = job_data.get("project_id", "unknown")
        psd_uri = job_data.get("psd_file_uri", "")
        render_config = job_data.get("render_config", {})

        logger.info(f"Processing render job {job_id} (project: {project_id})")

        try:
            await self._update_job_status(job_id, "STARTED", progress=0.0)
            local_psd_path = await self._download_psd(psd_uri, job_id)
            await self._update_job_status(job_id, "STARTED", progress=10.0)
            manifest = await self._parse_psd(local_psd_path, render_config)
            await self._update_job_status(job_id, "STARTED", progress=30.0)
            output_path = await self._execute_render(manifest, render_config, job_id)
            await self._update_job_status(job_id, "STARTED", progress=80.0)
            video_uri = await self._upload_result(output_path, project_id, job_id)
            await self._update_job_status(
                job_id, "FINISHED", progress=100.0, video_uri=video_uri
            )
            logger.info(f"Render job {job_id} completed -> {video_uri}")
            return {"status": "FINISHED", "job_id": job_id, "video_uri": video_uri}
        except Exception as e:
            import traceback

            traceback.print_exc()
            error_msg = f"Render job {job_id} failed: {e}"
            logger.error(f"Render job {job_id} failed: {e}")
            await self._update_job_status(job_id, "FAILED", error_message=str(e))
            return {"status": "FAILED", "job_id": job_id, "error": str(e)}
        finally:
            self._cleanup_workdir(job_id)

    async def _download_psd(self, psd_uri: str, job_id: str) -> str:
        local_path = os.path.join(self._work_dir, f"{job_id}_input.psd")
        if self._storage is not None:
            raw_adapter = self._storage
            if hasattr(self._storage, "_adapter"):
                raw_adapter = self._storage._adapter
            logger.debug(f"Resolved raw_adapter type: {type(raw_adapter).__name__}")
            if hasattr(raw_adapter, "parse_s3_uri"):
                bucket, key = raw_adapter.parse_s3_uri(psd_uri)
                result = raw_adapter.download_file(bucket, key, local_path)
                if not result.get("success"):
                    raise RuntimeError(f"Failed to download PSD: {result.get('error', 'unknown')}")
            else:
                import shutil

                shutil.copy2(psd_uri, local_path)
        else:
            import shutil

            shutil.copy2(psd_uri, local_path)
        logger.info(f"Downloaded PSD for job {job_id}: {local_path}")
        return local_path

    async def _parse_psd(self, psd_path: str, render_config: Dict[str, Any]) -> Any:
        if self._scripting is not None:
            from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import AssetId  # UNRESOLVED

            asset_id = AssetId(value=psd_path)
            manifest = self._scripting.parse_psd_to_script(
                asset_id, render_config=render_config
            )
            return manifest
        else:
            logger.warning("No scripting director wired — returning stub manifest")
            return {"source": psd_path, "config": render_config, "stub": True}

    async def _execute_render(
        self, manifest: Any, render_config: Dict[str, Any], job_id: str
    ) -> str:
        output_path = os.path.join(self._work_dir, f"{job_id}_output.mp4")
        if self._rendering is not None and not getattr(manifest, "stub", False):
            def progress_callback(event: Any) -> None:
                logger.debug(
                    f"Render progress job={job_id}: frame {getattr(event, 'current_frame', '?')}"
                )

            self._rendering.run_render_loop(
                timeline=manifest,
                compositor=None,
                layer_provider=lambda lid: None,
                resolution=tuple(render_config.get("resolution", [1080, 1920])),
                progress_callback=progress_callback,
                time_limit_seconds=render_config.get("time_limit_seconds"),
            )
        else:
            logger.warning(f"No rendering director wired — creating stub output at {output_path}")
            with open(output_path, "wb") as f:
                f.write(b"\x00" * 1024)
        logger.info(f"Render complete for job {job_id}: {output_path}")
        return output_path

    async def _publish_job_update(
        self, job_id: str, status: str, progress: float,
        current_frame: Optional[int] = None, total_frames: Optional[int] = None,
        video_uri: Optional[str] = None, error: Optional[str] = None,
    ) -> None:
        try:
            import json
            import redis

            from modules.api.src.infrastructure_queue_client import REDIS_URL

            r = redis.from_url(REDIS_URL)
            message = {
                "type": "job_progress" if status == "STARTED" else "job_finished" if status == "FINISHED" else "job_failed",
                "job_id": job_id,
                "status": status,
                "progress": progress,
            }
            if current_frame is not None:
                message["current_frame"] = current_frame
            if total_frames is not None:
                message["total_frames"] = total_frames
            if video_uri:
                message["video_file_uri"] = video_uri
            if error:
                message["error"] = error
            r.publish("job_updates", json.dumps(message))
            logger.debug(f"Published job update to Redis: {job_id} -> {status}")
        except Exception as e:
            logger.warning(f"Failed to publish job update to Redis: {e}")

    async def _upload_result(self, output_path: str, project_id: str, job_id: str) -> str:
        if self._storage is not None and hasattr(self._storage, "upload_file"):
            from modules.api.src.infrastructure_storage import VIDEO_BUCKET

            raw_adapter = self._storage
            if hasattr(self._storage, "_adapter"):
                raw_adapter = self._storage._adapter
            object_key = f"renders/{project_id}/{job_id}.mp4"
            upload_fn = getattr(raw_adapter, "upload_file", None)
            if (
                upload_fn
                and hasattr(upload_fn, "__code__")
                and "file_path" in upload_fn.__code__.co_varnames
            ):
                result = raw_adapter.upload_file(
                    file_path=output_path, bucket_name=VIDEO_BUCKET, object_key=object_key
                )
            else:
                with open(output_path, "rb") as f:
                    result_uri = self._storage.upload_file(f.read(), VIDEO_BUCKET, object_key)
                result = {"success": True, "uri": result_uri}
            if result.get("success"):
                return result["uri"]
            else:
                raise RuntimeError(f"Failed to upload result: {result.get('error', 'unknown')}")
        else:
            return f"file://{output_path}"

    async def _update_job_status(
        self, job_id: str, status: str, progress: float = 0.0,
        video_uri: Optional[str] = None, error_message: Optional[str] = None,
    ) -> None:
        if self._db_factory is None:
            logger.debug(f"DB not wired — skip status update: job={job_id} status={status}")
            return
        try:
            from sqlalchemy import select

            from src.infrastructure._02_persistence._03_orm.models.render_job import RenderJobModel  # UNRESOLVED

            async with self._db_factory() as session:
                result = await session.execute(
                    select(RenderJobModel).where(RenderJobModel.id == job_id)
                )
                job = result.scalar_one_or_none()
                if job:
                    job.status = status
                    job.progress = progress
                    if video_uri:
                        job.output_path = video_uri
                    if error_message:
                        job.error_message = error_message
                    await session.commit()
                    await self._publish_job_update(
                        job_id=job_id, status=status, progress=progress,
                        video_uri=video_uri, error=error_message,
                    )
                else:
                    logger.warning(f"Job {job_id} not found in DB for status update")
        except Exception as e:
            logger.error(f"Failed to update job status: {e}")

    def _cleanup_workdir(self, job_id: str) -> None:
        import glob

        pattern = os.path.join(self._work_dir, f"{job_id}_*")
        for f in glob.glob(pattern):
            try:
                os.remove(f)
                logger.debug(f"Cleaned up: {f}")
            except OSError:
                pass


__all__ = [
    "create_job",
    "transition_job",
    "update_progress",
    "check_policies",
    "complete_job",
    "fail_job",
    "get_job_statistics",
    "get_job_progress",
    "RenderJobProcessor",
]

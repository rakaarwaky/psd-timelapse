"""
Module: capabilities_manifest.py

Tujuan:
    Merged manifest concern for the system module — manifest/config type
    catalog (builder) and persistent render-manifest service.

Masalah:
    Manifest and config symbols were split across two files with stale import
    paths. Merged by concern; symbols dropped during the src->modules migration
    (LayoutConfig, ProducerConfig, RenderManifest) are provided as local
    lightweight placeholders so the type catalog stays self-contained.

Solusi:
    Single capability module: ManifestBuilder factory (type/config catalog) +
    create/load/save/update manifest service functions.
"""

from __future__ import annotations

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

    if not file_exists(str(manifest_path)):
        return None

    data = read_json_io(str(manifest_path))
    return ProjectManifest.from_dict(data)


def save_manifest(
    manifest: "ProjectManifest", storage_path: Optional[Union[str, Path]] = None
) -> Path:
    """Save manifest to storage."""
    root = Path(storage_path) if storage_path else Path("media")
    project_dir = root / manifest.project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = project_dir / "manifest.json"
    write_json_io(str(manifest_path), manifest.to_dict())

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

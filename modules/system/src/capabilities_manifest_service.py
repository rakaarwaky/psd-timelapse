"""
Module: manifest_service.py

Tujuan:
    Render state → Persistent render manifest

Masalah:
    Render progress and results need persistent tracking across restarts

Solusi:
    Service that creates, updates, and persists render manifests with job state and statistics
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union

from ..system_protocol import ManifestLayer, ProjectManifest, ProjectStatus
from .._04_io.io_service import (
    file_exists,
    read_json as read_json_io,
    write_json as write_json_io,
)

# ============================================================
# Manifest Management Functions
# ============================================================


def create_manifest(
    project_id: str,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
) -> ProjectManifest:
    """
    Create a new project manifest.
    """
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
) -> Optional[ProjectManifest]:
    """
    Load manifest from storage.
    """
    root = Path(storage_path) if storage_path else Path("media")
    manifest_path = root / project_id / "manifest.json"

    if not file_exists(str(manifest_path)):
        return None

    data = read_json_io(str(manifest_path))
    return ProjectManifest.from_dict(data)


def save_manifest(
    manifest: ProjectManifest, storage_path: Optional[Union[str, Path]] = None
) -> Path:
    """
    Save manifest to storage.
    """
    root = Path(storage_path) if storage_path else Path("media")
    project_dir = root / manifest.project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = project_dir / "manifest.json"
    write_json_io(str(manifest_path), manifest.to_dict())

    return manifest_path


def update_status(
    manifest: ProjectManifest,
    status: ProjectStatus,
    error_message: Optional[str] = None,
) -> ProjectManifest:
    """
    Update manifest status.
    """
    updates: Dict[str, Any] = {"status": status.value, "updated_at": datetime.now()}

    if status == ProjectStatus.RUNNING:
        updates["started_at"] = datetime.now().isoformat()
    elif status in (
        ProjectStatus.COMPLETED,
        ProjectStatus.FAILED,
        ProjectStatus.CANCELLED,
    ):
        updates["completed_at"] = datetime.now().isoformat()

    if error_message:
        updates["error_message"] = error_message

    return replace(manifest, **updates)


def update_progress(
    manifest: ProjectManifest,
    completed_frames: int,
) -> ProjectManifest:
    """
    Update render progress.
    """
    updates: Dict[str, Any] = {
        "completed_frames": completed_frames,
        "updated_at": datetime.now(),
    }

    if completed_frames >= manifest.total_frames:
        updates["status"] = ProjectStatus.COMPLETED.value
        updates["completed_at"] = datetime.now().isoformat()

    return replace(manifest, **updates)


def add_layer(
    manifest: ProjectManifest,
    layer_name: str,
    layer_index: int,
    visible: bool = True,
) -> ProjectManifest:
    """
    Add a layer to the manifest.
    """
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
    manifest: ProjectManifest,
    layer_name: str,
    status: str,
    frame_count: Optional[int] = None,
) -> ProjectManifest:
    """
    Update layer render status.
    """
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


def get_manifest_summary(manifest: ProjectManifest) -> Dict[str, Any]:
    """
    Get manifest summary.
    """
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

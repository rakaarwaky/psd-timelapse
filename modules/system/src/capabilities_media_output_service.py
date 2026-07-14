"""
Module: media_output_service.py

Tujuan:
    Rendered frames → Written media output file

Masalah:
    Output media needs format-specific writing (MP4 via FFmpeg, EXR via OpenEXR)

Solusi:
    Service that writes rendered output through appropriate media port (Video, EXR)
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from pathlib import Path
from types import MethodType, SimpleNamespace

from src.core._01_taxonomy._01_value_objects._13_system.media_output_constants import PROJECT_ID_DIGITS, PROJECT_ID_PARTS_MIN  # UNRESOLVED
from modules.system.src.infrastructure_io_service import read_json as read_json_io
from modules.system.src.infrastructure_io_service import write_json as write_json_io
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import ProjectManifest
from src.core._02_capabilities._05_system.system_protocol import MediaOutputConfig, MediaOutputPath  # UNRESOLVED


def _MediaOutputService____init__(self, config: MediaOutputConfig | None = None):
    """
    Initialize media output service.

    Args:
        config: Media output configuration (uses defaults if None)
    """
    self._config = config or MediaOutputConfig()


def _MediaOutputService__config(self) -> MediaOutputConfig:
    return self._config


def _MediaOutputService__create_project(
    self, project_id: str | None = None
) -> MediaOutputPath:
    """
    Create a new project with folder structure.

    Args:
        project_id: Optional custom ID.
                   - None or "." means session IS project (no subfolder)
                   - String means create subfolder with that name
                   - "auto" means generate sequential ID

    Returns:
        MediaOutputPath for the new project
    """
    if project_id is None:
        project_id = "."
    elif project_id == "auto":
        project_id = self._generate_auto_project_id(self._config.base_path)
    output_path = MediaOutputPath(
        base_path=self._config.base_path, project_id=project_id
    )
    # Replaced output_path.ensure_structure()
    output_path.project_root.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    manifest = ProjectManifest(
        project_id=project_id,
        created_at=now,
        updated_at=now,
        metadata={
            "fps": self._config.fps,
            "width": self._config.final_width,
            "height": self._config.final_height,
        },
    )
    self._save_manifest(output_path, manifest)
    return output_path


def _MediaOutputService__ensure_scenario_structure(
    self, output_path: MediaOutputPath
) -> None:
    """
    Ensure all hardcoded scenario subfolders exist within the project.
    This enforces the exclusive structure requirement.
    """
    project_root = output_path.project_root
    for folder_name in self.SCENARIO_FOLDERS:
        scenario_path = project_root / folder_name
        scenario_path.mkdir(parents=True, exist_ok=True)


def _MediaOutputService__get_project(self, project_id: str) -> MediaOutputPath:
    """Get MediaOutputPath for existing project."""
    return MediaOutputPath(base_path=self._config.base_path, project_id=project_id)


def _MediaOutputService__ensure_layer(
    self, output_path: MediaOutputPath, layer_name: str
) -> Path:
    """
    Ensure a layer folder exists within the project and update the manifest.

    Args:
        output_path: The MediaOutputPath for the current project.
        layer_name: The name of the layer to ensure.

    Returns:
        The Path to the frames directory for the specified layer.
    """
    # Replaced output_path.ensure_layer_structure(layer_name)
    output_path.calculate_animation_frames_dir(layer_name).mkdir(
        parents=True, exist_ok=True
    )
    manifest = self._load_manifest(output_path)
    if manifest and layer_name not in manifest.layers:
        new_layers = list(manifest.layers)
        new_layers.append(layer_name)
        updated_manifest = replace(
            manifest, layers=new_layers, updated_at=datetime.now()
        )
        self._save_manifest(output_path, updated_manifest)
    return output_path.get_layer_frames_dir(layer_name)


def _MediaOutputService__update_manifest_status(
    self, output_path: MediaOutputPath, status: str
) -> None:
    """Update project status in manifest."""
    manifest = self._load_manifest(output_path)
    if manifest:
        updated_manifest = replace(manifest, status=status, updated_at=datetime.now())
        self._save_manifest(output_path, updated_manifest)


def _MediaOutputService___generate_auto_project_id(base_path: Path) -> str:
    """
    Generate sequential project ID (e.g. 00001_HH:MM-DD-MM-YYYY).
    Scans base_path for pattern NNNNN_*
    """
    if not base_path.exists():
        return f"00001_{datetime.now().strftime('%H:%M-%d-%m-%Y')}"
    existing_dirs = [d for d in base_path.iterdir() if d.is_dir()]
    max_id = 0
    for path in existing_dirs:
        dirname = path.name
        try:
            parts = dirname.split("_")
            if (
                len(parts) >= PROJECT_ID_PARTS_MIN
                and parts[0].isdigit()
                and (len(parts[0]) == PROJECT_ID_DIGITS)
            ):
                current_id = int(parts[0])
                max_id = max(max_id, current_id)
        except ValueError:
            continue
    next_id = max_id + 1
    timestamp = datetime.now().strftime("%H:%M-%d-%m-%Y")
    return f"{next_id:0{PROJECT_ID_DIGITS}d}_{timestamp}"


def _MediaOutputService___save_manifest(
    self, output_path: MediaOutputPath, manifest: ProjectManifest
) -> None:
    """Save manifest JSON to project root."""
    manifest_path = output_path.manifest_path
    write_json_io(str(manifest_path), manifest.to_dict())


def _MediaOutputService___load_manifest(
    self, output_path: MediaOutputPath
) -> ProjectManifest | None:
    """Load manifest JSON from project root, returns None if missing."""
    manifest_path = output_path.manifest_path
    if not manifest_path.exists():
        return None
    data = read_json_io(str(manifest_path))
    return ProjectManifest.from_dict(data)


def _MediaOutputService__organize_output_files(
    self, output_path: MediaOutputPath
) -> None:
    """
    Organize files in the project root AND subfolders if they exceed threshold.
    Recursive (depth=1) to handle layer folders.
    Structure Rules:
    - allowed file extensions: .json, .png, .mp4
    - invalid extensions are removed
    - > 10 PNGs -> png_sequence/
    - > 10 MP4s -> mp4_sequence/
    """
    root = output_path.project_root
    if not root.exists():
        return
    self._organize_directory(root)
    for item in root.iterdir():
        if item.is_dir() and (not item.name.endswith("_sequence")):
            self._organize_directory(item)


def _MediaOutputService___organize_directory(self, directory: Path) -> None:
    """Internal helper to organize a single directory."""
    threshold = 10
    allowed_suffixes = {".json", ".png", ".mp4"}
    param_map = {".png": "png_sequence", ".mp4": "mp4_sequence"}
    files_by_ext = {ext: [] for ext in param_map}

    removed = 0
    for file_path in directory.iterdir():
        if not file_path.is_file():
            continue

        suffix = file_path.suffix.lower()
        if suffix not in allowed_suffixes:
            try:
                file_path.unlink()
                removed += 1
            except OSError as e:
                print(f"  Warning: Could not remove invalid file {file_path.name}: {e}")
            continue

        if suffix in param_map:
            files_by_ext[suffix].append(file_path)

    if removed:
        print(f"[Cleanup] Removed {removed} invalid file(s) from {directory.name}/")

    for ext, files in files_by_ext.items():
        if len(files) > threshold:
            target_folder = directory / param_map[ext]
            target_folder.mkdir(exist_ok=True)
            print(
                f"[Cleanup] Moving {len(files)} {ext} files to {directory.name}/{target_folder.name}/"
            )
            for f in files:
                try:
                    f.rename(target_folder / f.name)
                except OSError as e:
                    print(f"  Warning: Could not move {f.name}: {e}")


def MediaOutputService(*args, **kwargs):
    """Factory compatibility wrapper replacing class `MediaOutputService`."""
    _obj = SimpleNamespace(_capability_name="MediaOutputService")
    _obj.SCENARIO_FOLDERS = [
        "s01_path_resolution",
        "s02_easing_math",
        "s03_layout_basic_mapping",
        "s04_layout_visibility",
        "s05_layout_psd_scenarios",
        "s06_timeline_planning",
        "s07_layer_render",
        "s08_compositing",
        "s09_core_pipeline",
        "s10_brush_easing",
        "s11_brush_multi",
        "s12_overlay",
        "s13_smart_director",
        "s14_director_integration",
        "s15_final_pipeline",
        "s16_drag_and_drop",
        "s17_benchmark",
    ]
    setattr(
        _obj, "create_project", MethodType(_MediaOutputService__create_project, _obj)
    )
    setattr(
        _obj,
        "ensure_scenario_structure",
        MethodType(_MediaOutputService__ensure_scenario_structure, _obj),
    )
    setattr(_obj, "get_project", MethodType(_MediaOutputService__get_project, _obj))
    setattr(_obj, "ensure_layer", MethodType(_MediaOutputService__ensure_layer, _obj))
    setattr(
        _obj,
        "update_manifest_status",
        MethodType(_MediaOutputService__update_manifest_status, _obj),
    )
    setattr(
        _obj,
        "_generate_auto_project_id",
        _MediaOutputService___generate_auto_project_id,
    )
    setattr(
        _obj, "_save_manifest", MethodType(_MediaOutputService___save_manifest, _obj)
    )
    setattr(
        _obj, "_load_manifest", MethodType(_MediaOutputService___load_manifest, _obj)
    )
    setattr(
        _obj,
        "organize_output_files",
        MethodType(_MediaOutputService__organize_output_files, _obj),
    )
    setattr(
        _obj,
        "_organize_directory",
        MethodType(_MediaOutputService___organize_directory, _obj),
    )
    _MediaOutputService____init__(_obj, *args, **kwargs)
    setattr(_obj, "config", _MediaOutputService__config(_obj))
    return _obj

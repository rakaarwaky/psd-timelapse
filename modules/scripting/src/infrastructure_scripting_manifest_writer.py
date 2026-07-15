"""
Purpose: Adapts manifest/script writing I/O — writes CompositorManifest and LayerManifest to disk.
"""

import os
from datetime import datetime
from collections.abc import MutableMapping
from typing import Dict, List, Optional

from modules.shared.src.common.taxonomy_common_vo import FrameRate, FilePath, MessageVO
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths, OutputPaths
from modules.shared.src.scripting.contract_manifest_writer_port import (
    ManifestWriterPort as _port_manifest_writer,
)
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import (
    CompositorManifest,
    LayerManifest,
    ProjectManifest,
)
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import (
    TimelineEntity,
    TimelineAction,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    DesignNarrative,
    SequencePlan,
)
from modules.shared.src.scripting.taxonomy_scripting_document_entity import (
    LayerEntity,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DEFAULT_FPS,
)


class AdapterScriptingManifestWriter(_port_manifest_writer):
    """Infrastructure writer implementation for manifests and scripts.

    Handles low-level file write operations and directory creation.
    Uses XDG Base Directory Specification for Linux compliance.
    """

    def __init__(self):
        """Initialize with XDG directories."""
        XDGPaths.ensure_dirs()

    def generate_manifest(
        self,
        timeline: TimelineEntity,
        fps: Optional[FrameRate] = None,
        layer_names: Optional[MutableMapping[str, str]] = None,
        psd_path: Optional[str] = None,
    ) -> CompositorManifest:
        """Generate a compositor manifest from a timeline."""
        fps_val = int(getattr(fps, "fps", fps)) if fps is not None else DEFAULT_FPS
        total_duration = timeline.total_duration
        total_frames = int(total_duration * fps_val)

        layer_actions: Dict[str, List[TimelineAction]] = {}
        for action in timeline.actions:
            lid = str(action.layer_id)
            if lid not in layer_actions:
                layer_actions[lid] = []
            layer_actions[lid].append(action)

        layers = []
        for layer_id, actions in layer_actions.items():
            if not actions:
                continue

            anim_type = actions[0].reveal_style.value.lower() if actions else "drag"
            motion_type = getattr(actions[0], "motion", "") if actions else ""
            source_direction_type = getattr(actions[0], "source_direction", "") if actions else ""
            folder_name = layer_id.replace(" ", "_").replace("/", "_").lower()
            layer_name = layer_names.get(layer_id, layer_id) if layer_names else layer_id

            if anim_type == "none":
                # Static layer (e.g. background): visible for the whole timeline.
                start_frame, end_frame = 0, total_frames
                layer_duration = total_duration
            else:
                min_start = min(a.start_time for a in actions)
                max_end = max(a.start_time + a.duration for a in actions)
                start_frame = int(min_start * fps_val)
                end_frame = int(max_end * fps_val)
                layer_duration = max_end - min_start
            layers.append(
                LayerManifest(
                    id=layer_id,
                    name=layer_name,
                    sequence_folder=f"{folder_name}/",
                    animation_type=anim_type,
                    motion=motion_type,
                    source_direction=source_direction_type,
                    visible_range=(start_frame, end_frame),
                    duration=round(layer_duration, 3),
                )
            )

        return CompositorManifest(
            psd_path=psd_path,
            total_frames=total_frames,
            fps=fps_val,
            duration_seconds=total_duration,
            layers=layers,
        )

    def save_manifest(
        self,
        manifest: CompositorManifest,
        output_path: Optional[FilePath] = None,
        psd_path: Optional[str] = None,
    ) -> FilePath:
        """Persist a compositor manifest to disk and return the written path.
        
        Uses XDG data directory as default if no output_path specified:
        ~/.local/share/psd-timelapse/manifest/scripting-manifest-<timestamp>.json
        """
        if output_path is None:
            # Use XDG data directory as default
            if psd_path:
                psd_filename = os.path.splitext(os.path.basename(psd_path))[0]
                file_path = str(XDGPaths.data_dir() / "manifest" / f"scripting-manifest-{psd_filename}.json")
            else:
                file_path = str(OutputPaths.manifest_path())
        else:
            path_val = output_path.value
            if os.path.isdir(path_val):
                if psd_path:
                    psd_filename = os.path.splitext(os.path.basename(psd_path))[0]
                    file_path = os.path.join(path_val, f"scripting-manifest-{psd_filename}.json")
                else:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    file_path = os.path.join(path_val, f"scripting-manifest-{timestamp}.json")
            else:
                file_path = path_val

        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as fh:
            fh.write(manifest.to_json())

        return FilePath(value=file_path)

    def generate_python_script(self, timeline: TimelineEntity) -> MessageVO:
        """Generate Python script representing the timeline."""
        lines = []

        lines.append('"""')
        lines.append("Generated Animation Script")
        lines.append("==========================")
        lines.append("Auto-generated by ScriptDirector.")
        lines.append('"""')
        lines.append("# Imports for PSD Timelapse Scripting")
        lines.append(
            "from src.core._02_capabilities._01_scripting.scripting_protocol import ("
        )
        lines.append("    Action,")
        lines.append("    EasingCurve,")
        lines.append("    EasingType,")
        lines.append("    RevealStyle,")
        lines.append("    TimelineEntity,")
        lines.append("    Vector2,")
        (lines.append(")"))
        lines.append("")
        lines.append("def load_script() -> TimelineEntity:")
        lines.append('    """Factory function to return the planned timeline."""')
        lines.append("    timeline = TimelineEntity()")
        lines.append("")

        for idx, action in enumerate(timeline.actions):
            lines.append(
                f"    # Action {idx}: {action.reveal_style.name} on {action.layer_id}"
            )

            easing_str = "None"
            if getattr(action, "easing", None):
                easing_type_str = f"EasingType.{action.easing.easing_type.name}"
                easing_str = (
                    f"EasingCurve({easing_type_str}, overshoot={action.easing.overshoot})"
                )

            target_pos_str = "None"
            if getattr(action, "target_position", None):
                target_pos_str = (
                    f"Vector2({action.target_position.x}, {action.target_position.y})"
                )

            lines.append(f"    action_{idx} = Action(")
            lines.append(f'        layer_id="{action.layer_id}",')
            lines.append(f"        reveal_style=RevealStyle.{action.reveal_style.name},")
            lines.append(f"        start_time={action.start_time},")
            lines.append(f"        duration={action.duration},")
            lines.append(f"        target_position={target_pos_str},")
            lines.append(f"        easing={easing_str}")
            lines.append("    )")
            lines.append(f"    timeline.add_action(action_{idx})")
            lines.append("")

        lines.append("    return timeline")
        lines.append("")

        return MessageVO(value="\n".join(lines))

    def save_script(self, script_content: MessageVO, output_path: Optional[FilePath] = None) -> FilePath:
        """Persist generated script content to disk and return the written path.
        
        Uses XDG data directory as default if no output_path specified:
        ~/.local/share/psd-timelapse/output/script.py
        """
        if output_path is None:
            # Use XDG data directory as default
            file_path = str(OutputPaths.output_dir() / "script.py")
        else:
            file_path = output_path.value

        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as fh:
            fh.write(script_content.value)

        return FilePath(value=file_path)

    def build_project_manifest(
        self,
        narrative: DesignNarrative,
        layers: List[LayerEntity],
        plan: Optional[SequencePlan] = None,
    ) -> ProjectManifest:
        """Build a project manifest from narrative and layer metadata."""
        project_id = getattr(narrative, "title", "untitled").lower().replace(" ", "_")
        now = datetime.now()

        layer_names = [
            getattr(layer, "name", f"layer_{i}") for i, layer in enumerate(layers)
        ]

        metadata = {
            "chapter_count": getattr(narrative, "chapter_count", 0),
            "is_complex": getattr(narrative, "is_complex", False),
            "has_plan": plan is not None,
        }

        return ProjectManifest(
            project_id=project_id,
            created_at=now,
            updated_at=now,
            layers=layer_names,
            metadata=metadata,
        )

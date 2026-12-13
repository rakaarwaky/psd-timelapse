"""Run-planning capability: work layout, manifest reading, archival, and timing."""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from typing import Any

from modules.compositor.src.contract_compositor_protocol import (
    ICompositorRunPlanningProtocol,
    ManifestPlannerVO,
)
from modules.compositor.src.taxonomy_compositor_preparation_vo import (
    SCENE_TEXTURE_DIR,
    CompositorManifestsVO,
    CompositorRunPathsVO,
    CompositorTimingVO,
)
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.taxonomy_xdg_paths_vo import XDGPaths


# ─── Block 1: Module Declaration ───
class CapabilitiesCompositorRunPlanning(ICompositorRunPlanningProtocol):
    """Reserve one run's folders and validate the manifests its planners wrote."""

    def __init__(self) -> None:
        pass

    # ─── Block 2: Module Contract ───
    def reserve_run_paths(
        self, source_path: Path, work_dir: Path
    ) -> CompositorRunPathsVO:
        """Create the run's exclusive work folder and name both manifests.

        Each run owns a uuid-stamped subdirectory under ``work_dir`` so two
        independent processes given the same work directory and PSD stem no
        longer overwrite each other's manifests and scene textures (review/3
        BE-007); the in-process run lock only serializes one container.
        """
        # Step 1: Resolve the work directory and make it exist.
        resolved_work_dir = work_dir.expanduser().resolve()
        resolved_work_dir.mkdir(parents=True, exist_ok=True)
        # Step 2: Claim an exclusive run subdirectory, then its texture folder.
        run_id = f"{source_path.stem}-{uuid.uuid4().hex[:12]}"
        run_dir = resolved_work_dir / run_id
        run_dir.mkdir(parents=False, exist_ok=False)
        scene_tex_dir = run_dir / SCENE_TEXTURE_DIR
        scene_tex_dir.mkdir(parents=True, exist_ok=True)
        # Step 3: Name both planned manifests from the source stem.
        stem = source_path.stem
        return CompositorRunPathsVO(
            source_path=source_path,
            work_dir=run_dir,
            scene_tex_dir=scene_tex_dir,
            scripting_manifest_path=run_dir / f"scripting-manifest-{stem}.json",
            animator_manifest_path=run_dir / f"animator-manifest-{stem}.json",
        )

    def manifest_planner_vo(self, paths: CompositorRunPathsVO) -> ManifestPlannerVO:
        """Return pre-constructed VO objects for the subsystem manifest calls.

        Constructs the taxonomy path VOs inside this capability so the
        orchestrator never calls ``str()`` on a ``Path`` itself (AES405).
        """
        return ManifestPlannerVO(
            psd_path=PsdFilePathVO(value=str(paths.source_path)),
            scripting_manifest_path=ManifestPathVO(
                value=str(paths.scripting_manifest_path)
            ),
            animator_manifest_path=FilePath(value=str(paths.animator_manifest_path)),
        )

    def read_generated_manifests(
        self, paths: CompositorRunPathsVO
    ) -> CompositorManifestsVO:
        """Read both manifests and reject layer structures the pipeline cannot use."""
        animator_manifest = self._read_json_manifest(paths.animator_manifest_path)
        scripting_manifest = self._read_json_manifest(paths.scripting_manifest_path)
        try:
            declared_total_frames = int(animator_manifest["total_frames"])
            declared_fps = float(animator_manifest["fps"])
        except KeyError as error:
            raise ValueError(
                f"Animator manifest is missing required key: {error}"
            ) from error
        return CompositorManifestsVO(
            scripting_layers=self._scripting_layers(scripting_manifest),
            animator_layers=self._animator_layers(animator_manifest),
            declared_total_frames=declared_total_frames,
            declared_fps=declared_fps,
        )

    def archive_generated_manifests(self, paths: CompositorRunPathsVO) -> None:
        """Copy both generated manifests into this run's archive folder."""
        self._archive_run_manifests(
            paths.source_path,
            paths.scripting_manifest_path,
            paths.animator_manifest_path,
            target_dir=paths.work_dir,
        )

    @staticmethod
    def _archive_run_manifests(
        source_path: Path,
        scripting_manifest_path: Path,
        animator_manifest_path: Path,
        target_dir: Path | None = None,
    ) -> None:
        """Copy run manifests into the per-PSD XDG manifest folder."""
        if target_dir is not None:
            manifests_dir = (
                target_dir if target_dir.name == "manifest" else target_dir / "manifest"
            )
        else:
            manifests_dir = XDGPaths.psd_output_dir(source_path.stem) / "manifest"
        manifests_dir.mkdir(parents=True, exist_ok=True)
        for src, name in (
            (scripting_manifest_path, f"scripting-manifest-{source_path.stem}.json"),
            (animator_manifest_path, f"animator-manifest-{source_path.stem}.json"),
        ):
            dst = manifests_dir / name
            if src.resolve() != dst.resolve():
                shutil.copy2(src, dst)

    def validate_frame_timing(
        self, manifests: CompositorManifestsVO
    ) -> CompositorTimingVO:
        """Accept only a positive frame count and frame rate to composite."""
        if manifests.declared_total_frames <= 0 or manifests.declared_fps <= 0:
            raise ValueError(
                "Animator manifest must contain positive frame count and FPS"
            )
        return CompositorTimingVO(
            total_frames=manifests.declared_total_frames,
            fps=manifests.declared_fps,
        )

    # ─── Block 3: Module Helpers ───
    def __repr__(self) -> str:
        return "CapabilitiesCompositorRunPlanning()"

    @classmethod
    def create_default(cls) -> CapabilitiesCompositorRunPlanning:
        """Return a run-planning capability with default configuration."""
        return cls()

    @staticmethod
    def _read_json_manifest(manifest_path: Path) -> dict[str, Any]:
        """Read one generated manifest and report malformed JSON with its position."""
        try:
            return json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Pipeline manifest is not valid JSON "
                f"({error.msg}, line {error.lineno})"
            ) from error

    @staticmethod
    def _scripting_layers(manifest: dict[str, Any]) -> list[dict[str, object]]:
        """Return the scripting manifest layers or reject the manifest shape."""
        manifest_layers = manifest.get("layers")
        if not isinstance(manifest_layers, list):
            raise TypeError("Pipeline manifests have incompatible layer structures")
        return manifest_layers

    @staticmethod
    def _animator_layers(manifest: dict[str, Any]) -> dict[str, object]:
        """Return the animator manifest layers or reject the manifest shape."""
        animator_layers = manifest.get("layers")
        if not isinstance(animator_layers, dict):
            raise TypeError("Pipeline manifests have incompatible layer structures")
        return animator_layers


__all__ = ["CapabilitiesCompositorRunPlanning"]

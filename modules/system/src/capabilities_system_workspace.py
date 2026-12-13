"""Local filesystem capability for System run workspaces and cleanup."""

import logging
import os
import shutil
from datetime import UTC, datetime
from pathlib import Path

from modules.shared.src.taxonomy_common_vo import FilePath, Uuid
from modules.shared.src.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.taxonomy_xdg_paths_vo import (
    RUN_FOLDER_TIMESTAMP_FORMAT,
    XDGPaths,
)
from modules.system.src.contract_system_protocol import (
    ISystemWorkspaceProtocol,
)
from modules.system.src.taxonomy_system_constant import (
    VENV_LINK_NAME,
    WORKSPACE_DIR_NAME,
    WorkspaceInitResult,
)
from modules.system.src.taxonomy_system_vo import (
    RenderRequestVO,
    RunPathsVO,
    SystemConfigVO,
    ToggleVO,
)
from modules.system.src.utility_orphan_cleanup import prune_orphan_runs


# ─── Block 1: Module Declaration ────────────────────────────────────────────────────
class CapabilitiesSystemWorkspace(ISystemWorkspaceProtocol):
    """Validate local PSD input and manage one isolated run directory."""

    # ─── Block 2: Module Contract ───────────────────────────────────────────────────────────────
    def validate_input(self, request: RenderRequestVO) -> ToggleVO:
        """Reject missing, non-file, and unsupported PSD inputs."""
        input_path = Path(request.input_path.value).expanduser()
        if not input_path.is_file():
            raise FileNotFoundError(f"PSD input not found: {input_path}")
        if input_path.suffix.lower() != ".psd":
            raise ValueError(f"Unsupported PSD extension: {input_path.suffix}")
        return ToggleVO(value=True)

    def prepare(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        config: SystemConfigVO,
    ) -> RunPathsVO:
        """Create deterministic workspace, output, and JSONL evidence paths.

        Outputs follow the per-PSD timestamped run layout:
        <output_dir>/<psd-stem>-<YYYY-MM-DD_HHhMMmSSs>/, and the manifest
        workspace the same folder under <workspace_dir>. Both directories
        default to the XDG data dir, so the default layout is
        <data_dir>/<psd-stem>-<timestamp>/ (M4: the configured directories are
        honoured here, they were previously deleted with `del config`).
        """
        # Hygiene: remove orphaned run folders from past failed/cancelled runs
        # before starting a fresh one. Sweep the XDG data dir plus every
        # configured root so orphans in a custom output or workspace dir are
        # reclaimed too (OD-1: three-root set, deduplicated, sorted).
        roots = sorted(
            {
                XDGPaths.data_dir(),
                Path(config.output_dir.value).expanduser().resolve(),
                Path(config.workspace_dir.value).expanduser().resolve(),
            }
        )
        for root in roots:
            self.prune_orphan_runs(root)
        psd_stem = Path(request.input_path.value).stem
        timestamp = datetime.now(UTC).astimezone().strftime(RUN_FOLDER_TIMESTAMP_FORMAT)
        run_dir = self._run_dir(config.output_dir, psd_stem, timestamp)

        workspace_dir = self._run_dir(config.workspace_dir, psd_stem, timestamp)
        workspace_path = workspace_dir / "manifest"
        workspace_path.mkdir(parents=True, exist_ok=True)

        if request.output_path is None:
            if request.png_sequence:
                output_path = run_dir / f"{psd_stem}_frames"
                output_path.mkdir(parents=True, exist_ok=True)
            else:
                output_path = run_dir / f"{psd_stem}.mp4"
                output_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            output_path = Path(request.output_path.value).expanduser()
            if request.png_sequence:
                output_path.mkdir(parents=True, exist_ok=True)
            else:
                output_path.parent.mkdir(parents=True, exist_ok=True)

        log_dir = run_dir / "log"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / f"{run_id}.jsonl"
        return RunPathsVO(
            run_id=run_id,
            output_path=FilePath(value=str(output_path.resolve())),
            workspace_path=FilePath(value=str(workspace_path.resolve())),
            log_path=FilePath(value=str(log_path.resolve())),
        )

    def cleanup(self, paths: RunPathsVO, preserve_debug: bool = False) -> ToggleVO:
        """Remove unsuccessful output and isolated temporary workspace.

        Run evidence lives in the per-PSD log folder (not the temp
        workspace), so it survives cleanup by construction.
        """
        workspace_path = Path(paths.workspace_path.value)
        output_path = Path(paths.output_path.value)
        if not preserve_debug:
            if output_path.is_dir():
                shutil.rmtree(output_path, ignore_errors=True)
            else:
                output_path.unlink(missing_ok=True)
            for child in workspace_path.iterdir():
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
        return ToggleVO(value=True)

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        """Initialize local .psdtimelapse and .venv symlinks directly pointing to XDG."""
        target_path = self._resolve_target_path(target_dir)
        data_xdg = self._ensure_data_dir()
        self._ensure_dot_psd_link(target_path, data_xdg)
        self._ensure_venv_link(target_path)
        created_links = self._ensure_gitignore(target_path)
        return created_links

    # ─── Block 3: Module Helpers ───────────────────────────────────────────────────
    def __repr__(self) -> str:
        return "CapabilitiesSystemWorkspace()"

    @staticmethod
    def prune_orphan_runs(data_dir: Path | None = None) -> int:
        """Delete orphan run folders (no ``.mp4``, no completed evidence) under the data dir.

        Best-effort sweep: folders containing an ``.mp4``, folders whose
        evidence recorded a completed render, the ``venv`` directory, and
        symlinks are never touched. Returns the count removed. Invoked
        automatically at the start of every render via ``prepare()``.
        """
        return prune_orphan_runs(data_dir)

    @staticmethod
    def _resolve_target_path(target_dir: FilePath | None) -> Path:
        """Resolve the workspace target dir, defaulting to the CWD."""
        if target_dir is not None:
            return Path(target_dir.value).expanduser().resolve()
        return Path.cwd().resolve()

    @staticmethod
    def _run_dir(base: FilePath, psd_stem: str, timestamp: str) -> Path:
        """Place one per-PSD run folder under a configured directory."""
        return Path(base.value).expanduser() / f"{psd_stem}-{timestamp}"

    @staticmethod
    def _ensure_data_dir() -> Path:
        """Create and return the XDG data directory."""
        data_xdg = XDGPaths.data_dir()
        data_xdg.mkdir(parents=True, exist_ok=True)
        return data_xdg

    @staticmethod
    def _ensure_dot_psd_link(target_path: Path, data_xdg: Path) -> None:
        """Point .psdtimelapse at the XDG data dir without destroying content (S3)."""
        dot_psd = target_path / ".psdtimelapse"
        if dot_psd.is_dir() and not dot_psd.is_symlink():
            # A real directory may hold user data: reuse it, never rmtree it.
            return
        if dot_psd.is_symlink() or dot_psd.exists():
            dot_psd.unlink()
        try:
            os.symlink(data_xdg, dot_psd, target_is_directory=True)
        except OSError as exc:
            logging.getLogger(LOGGER_NAME).warning(
                "failed to create .psdtimelapse symlink at %s: %s; falling back to directory",
                dot_psd, exc
            )
            dot_psd.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _ensure_venv_link(target_path: Path) -> None:
        """Point .venv in target_path at the XDG venv dir if it exists (S3)."""
        venv_xdg = XDGPaths.venv_dir()
        if not venv_xdg.exists():
            return
        dot_venv = target_path / VENV_LINK_NAME
        if dot_venv.is_dir() and not dot_venv.is_symlink():
            return
        if dot_venv.is_symlink() or dot_venv.exists():
            dot_venv.unlink()
        try:
            os.symlink(venv_xdg, dot_venv, target_is_directory=True)
        except OSError as exc:
            logging.getLogger(LOGGER_NAME).warning(
                "failed to create .venv symlink at %s: %s",
                dot_venv, exc
            )

    @staticmethod
    def _ensure_gitignore(target_path: Path) -> dict[str, str]:
        """Ignore .psdtimelapse and .venv in .gitignore and report created links."""
        dot_psd = target_path / ".psdtimelapse"
        dot_venv = target_path / VENV_LINK_NAME
        created_links: dict[str, str] = {
            "workspace": f"{dot_psd} -> {XDGPaths.data_dir()}",
        }
        if dot_venv.is_symlink() or dot_venv.exists():
            created_links["venv"] = f"{dot_venv} -> {XDGPaths.venv_dir()}"
        git_ignore = target_path / ".gitignore"
        entries = [WORKSPACE_DIR_NAME, VENV_LINK_NAME]
        if git_ignore.exists():
            content = git_ignore.read_text(encoding="utf-8")
            missing = [e for e in entries if e not in content]
            if missing:
                with git_ignore.open("a", encoding="utf-8") as f:
                    for m in missing:
                        f.write(f"\n{m}\n")
                created_links["gitignore"] = f"updated with {', '.join(missing)}"
        else:
            git_ignore.write_text("\n".join(entries) + "\n", encoding="utf-8")
            created_links["gitignore"] = f"created with {', '.join(entries)}"
        return created_links


__all__ = ["CapabilitiesSystemWorkspace"]

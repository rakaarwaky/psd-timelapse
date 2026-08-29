"""Local filesystem capability for System run workspaces and cleanup."""

import os
import shutil
from datetime import UTC, datetime
from pathlib import Path

from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.system.contract_system_services_protocol import (
    SystemWorkspaceProtocol,
)
from modules.shared.src.system.taxonomy_system_constant import WorkspaceInitResult
from modules.shared.src.system.taxonomy_system_vo import (
    RenderRequestVO,
    RunPathsVO,
    SystemConfigVO,
    ToggleVO,
)


class CapabilitiesSystemWorkspace(SystemWorkspaceProtocol):
    """Validate local PSD input and manage one isolated run directory."""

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

        Outputs follow the per-PSD timestamped XDG layout:
        <data_dir>/<psd-stem>-<detik-menit-jam-tanggal-bulan-tahun>/
        """
        del config
        psd_stem = Path(request.input_path.value).stem
        timestamp = (
            datetime.now(UTC).astimezone().strftime("%S-%M-%H-%d-%m-%Y")
        )
        run_dir = XDGPaths.psd_output_dir(psd_stem, timestamp=timestamp)

        workspace_path = run_dir / "manifest"
        workspace_path.mkdir(parents=True, exist_ok=True)

        if request.output_path is None:
            output_path = run_dir / f"{psd_stem}.mp4"
        else:
            output_path = Path(request.output_path.value).expanduser()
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
            output_path.unlink(missing_ok=True)
            for child in workspace_path.iterdir():
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
        return ToggleVO(value=True)

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        """Initialize local .psdtimelapse symlink directly pointing to XDG data dir."""
        target_path = self._resolve_target_path(target_dir)
        data_xdg = self._ensure_data_dir()
        self._ensure_dot_psd_link(target_path, data_xdg)
        created_links = self._ensure_gitignore(target_path)
        return created_links

    @staticmethod
    def _resolve_target_path(target_dir: FilePath | None) -> Path:
        """Resolve the workspace target dir, defaulting to the CWD."""
        if target_dir is not None:
            return Path(target_dir.value).expanduser().resolve()
        return Path.cwd().resolve()

    @staticmethod
    def _ensure_data_dir() -> Path:
        """Create and return the XDG data directory."""
        data_xdg = XDGPaths.data_dir()
        data_xdg.mkdir(parents=True, exist_ok=True)
        return data_xdg

    @staticmethod
    def _ensure_dot_psd_link(target_path: Path, data_xdg: Path) -> None:
        """Point .psdtimelapse at the XDG data dir, falling back to a dir."""
        dot_psd = target_path / ".psdtimelapse"
        CapabilitiesSystemWorkspace._remove_existing_path(dot_psd)
        try:
            os.symlink(data_xdg, dot_psd, target_is_directory=True)
        except OSError:
            dot_psd.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _remove_existing_path(path: Path) -> None:
        """Delete any existing symlink, file, or directory tree at path."""
        if not path.is_symlink() and not path.exists():
            return
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path, ignore_errors=True)
        else:
            path.unlink(missing_ok=True)

    @staticmethod
    def _ensure_gitignore(target_path: Path) -> dict[str, str]:
        """Ignore .psdtimelapse in .gitignore and report created links."""
        dot_psd = target_path / ".psdtimelapse"
        created_links: dict[str, str] = {
            "workspace": f"{dot_psd} -> {XDGPaths.data_dir()}",
        }
        git_ignore = target_path / ".gitignore"
        entry = ".psdtimelapse"
        if git_ignore.exists():
            content = git_ignore.read_text(encoding="utf-8")
            if entry not in content:
                with git_ignore.open("a", encoding="utf-8") as f:
                    f.write(f"\n{entry}\n")
                created_links["gitignore"] = "updated with .psdtimelapse"
        else:
            git_ignore.write_text(f"{entry}\n", encoding="utf-8")
            created_links["gitignore"] = "created with .psdtimelapse"
        return created_links


__all__ = ["CapabilitiesSystemWorkspace"]

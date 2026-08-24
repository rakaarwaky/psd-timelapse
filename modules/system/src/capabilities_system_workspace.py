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

        Outputs follow the per-PSD XDG layout:
        <data_dir>/<psd-stem>/manifest/ · <psd_dir>/log/<run-id>.jsonl ·
        <psd_dir>/<stem>.mp4
        """
        workspace_root = Path(config.workspace_dir.value).expanduser()
        psd_stem = Path(request.input_path.value).stem
        timestamp = (
            datetime.now(UTC).astimezone().strftime("%Y%m%d-%H%M%S")
        )
        workspace_path = workspace_root / f"{psd_stem}-{timestamp}"
        workspace_path.mkdir(parents=True, exist_ok=True)

        psd_dir = XDGPaths.psd_output_dir(psd_stem)

        if request.output_path is None:
            output_path = psd_dir / f"{psd_stem}.mp4"
        else:
            output_path = Path(request.output_path.value).expanduser()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        log_dir = psd_dir / "log"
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
        """Initialize local .psdtimelapse directory with an XDG runs symlink."""
        target_path = (
            Path(target_dir.value).expanduser().resolve()
            if target_dir is not None
            else Path.cwd().resolve()
        )

        data_xdg = XDGPaths.data_dir()
        data_xdg.mkdir(parents=True, exist_ok=True)

        dot_psd = target_path / ".psdtimelapse"
        dot_psd.mkdir(parents=True, exist_ok=True)

        created_links: dict[str, str] = {
            "workspace": str(dot_psd),
        }

        link_path = dot_psd / "runs"
        if link_path.is_symlink() or link_path.exists():
            if link_path.is_dir() and not link_path.is_symlink():
                shutil.rmtree(link_path, ignore_errors=True)
            else:
                link_path.unlink(missing_ok=True)
        try:
            os.symlink(data_xdg, link_path, target_is_directory=True)
        except OSError:
            link_path.mkdir(parents=True, exist_ok=True)
        created_links["runs"] = f"{link_path} -> {data_xdg}"

        git_ignore = target_path / ".gitignore"
        entry = ".psdtimelapse/"
        if git_ignore.exists():
            content = git_ignore.read_text(encoding="utf-8")
            if entry not in content and ".psdtimelapse" not in content:
                with git_ignore.open("a", encoding="utf-8") as f:
                    f.write(f"\n{entry}\n")
                created_links["gitignore"] = "updated with .psdtimelapse/"
        else:
            git_ignore.write_text(f"{entry}\n", encoding="utf-8")
            created_links["gitignore"] = "created with .psdtimelapse/"

        return created_links


__all__ = ["CapabilitiesSystemWorkspace"]

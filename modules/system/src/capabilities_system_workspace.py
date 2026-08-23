"""Local filesystem capability for System run workspaces and cleanup."""

import shutil
from pathlib import Path

from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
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
        """Create deterministic workspace, output, and JSONL evidence paths."""
        workspace_root = Path(config.workspace_dir.value).expanduser()
        workspace_path = workspace_root / str(run_id)
        workspace_path.mkdir(parents=True, exist_ok=True)

        if request.output_path is None:
            output_root = Path(config.output_dir.value).expanduser()
            output_path = output_root / f"{Path(request.input_path.value).stem}.mp4"
        else:
            output_path = Path(request.output_path.value).expanduser()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        log_path = workspace_path / "run-evidence.jsonl"
        return RunPathsVO(
            run_id=run_id,
            output_path=FilePath(value=str(output_path.resolve())),
            workspace_path=FilePath(value=str(workspace_path.resolve())),
            log_path=FilePath(value=str(log_path.resolve())),
        )

    def cleanup(self, paths: RunPathsVO, preserve_debug: bool = False) -> ToggleVO:
        """Remove unsuccessful output and isolated temporary workspace."""
        workspace_path = Path(paths.workspace_path.value)
        output_path = Path(paths.output_path.value)
        if not preserve_debug:
            output_path.unlink(missing_ok=True)
            evidence_path = workspace_path / "run-evidence.jsonl"
            for child in workspace_path.iterdir():
                if child == evidence_path:
                    continue
                if child.is_dir():
                    shutil.rmtree(child, ignore_errors=True)
                else:
                    child.unlink(missing_ok=True)
        return ToggleVO(value=True)

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        """Initialize local .psdtimelapse directory with XDG symlinks."""
        import os

        from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths

        target_path = (
            Path(target_dir.value).expanduser().resolve()
            if target_dir is not None
            else Path.cwd().resolve()
        )

        manifest_xdg = XDGPaths.data_dir() / "manifest"
        log_xdg = XDGPaths.state_dir() / "log"
        output_xdg = XDGPaths.videos_dir()

        manifest_xdg.mkdir(parents=True, exist_ok=True)
        log_xdg.mkdir(parents=True, exist_ok=True)
        output_xdg.mkdir(parents=True, exist_ok=True)

        dot_psd = target_path / ".psdtimelapse"
        dot_psd.mkdir(parents=True, exist_ok=True)

        links = {
            "manifests": manifest_xdg,
            "log": log_xdg,
            "output": output_xdg,
        }

        created_links: dict[str, str] = {
            "workspace": str(dot_psd),
        }

        for link_name, xdg_target in links.items():
            link_path = dot_psd / link_name
            if link_path.is_symlink() or link_path.exists():
                if link_path.is_dir() and not link_path.is_symlink():
                    shutil.rmtree(link_path, ignore_errors=True)
                else:
                    link_path.unlink(missing_ok=True)
            try:
                os.symlink(xdg_target, link_path, target_is_directory=True)
            except OSError:
                link_path.mkdir(parents=True, exist_ok=True)
            created_links[link_name] = f"{link_path} -> {xdg_target}"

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

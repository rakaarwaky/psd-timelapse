"""
Purpose: CLI main entry point — parses sys.argv and dispatches to module commands.
"""

import json
import os
import sys

USAGE = """Usage: python modules/root_cli_main_entry.py <command> [args]

Commands:
  scripting <parse|classify|validate|run-pipeline> <file.psd>
  animator  <file.psd | manifest.json>
  compositor <compose|load|info> <file.psd> [--output out.mp4] [--gpu]
  system    <config get|load|save|status|jobs> [args]
  <file.psd>                   (default: run full pipeline)
"""


def _exit(msg: str, code: int = 1) -> None:
    print(msg)
    sys.exit(code)


def _require_file(path: str) -> str:
    if not os.path.exists(path):
        _exit(f"Error: File not found: {path}")
    return path


def _print_json(obj: object) -> None:
    print(json.dumps(obj, indent=2, default=str))


# ── Scripting ────────────────────────────────────────────────────────


def _cmd_scripting(args: list[str]) -> None:
    from modules.scripting.src.root_scripting_container import ScriptingContainer
    from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO

    if len(args) < 2:
        _exit("Usage: scripting <parse|classify|validate|run-pipeline> <file.psd>")

    subcommand, file_path_str = args[0], args[1]
    _require_file(file_path_str)

    container = ScriptingContainer()
    cmd = container.orchestrator

    file_path = PsdFilePathVO(value=file_path_str)

    try:
        if subcommand == "parse":
            res = cmd.parse_psd(file_path)
            _print_json([getattr(layer, "name", str(i)) for i, layer in enumerate(res)])
        elif subcommand == "classify":
            layers = cmd.parse_psd(file_path)
            res = cmd.classify_layers(layers)
            _print_json(
                [
                    {
                        "category": c.category,
                        "reveal_style": c.reveal_style,
                        "reason": c.reason,
                    }
                    for c in res
                ]
            )
        elif subcommand == "validate":
            res = cmd.validate_psd(file_path)
            _print_json(
                {"width": res.width, "height": res.height, "layers": res.layer_count}
            )
        elif subcommand == "run-pipeline":
            from modules.cli.src.surface_cli_scripting_command import ScriptingCommand

            scripting_cmd = ScriptingCommand(cmd)
            scripting_cmd.run_pipeline(file_path)
        else:
            _exit(
                f"Unknown scripting subcommand: {subcommand}\nAvailable: parse, classify, validate, run-pipeline"
            )
    except (KeyError, OSError, RuntimeError, TypeError, ValueError) as e:
        _exit(f"Execution failed: {e}")


# ── Animator ─────────────────────────────────────────────────────────


def _cmd_animator(args: list[str]) -> None:
    from modules.animator.src.root_animator_container import AnimatorContainer
    from modules.shared.src.common.taxonomy_common_vo import FilePath

    if len(args) < 1:
        _exit("Usage: animator <file.psd | manifest.json>")

    file_path_str = args[0]
    _require_file(file_path_str)

    container = AnimatorContainer()
    orchestrator = container.orchestrator

    try:
        if file_path_str.endswith(".json") and "scripting-manifest" in os.path.basename(
            file_path_str
        ):
            manifest = orchestrator.read_manifest(FilePath(value=file_path_str))
            animator_manifest = orchestrator.calculate_timeline(manifest)
            psd_path = FilePath(value=manifest.psd_path or file_path_str)
            saved = orchestrator.write_manifest(animator_manifest, psd_path=psd_path)
            _print_json({"success": True, "animator_manifest": saved.value})
        else:
            from modules.cli.src.surface_cli_animator_command import AnimatorCommand

            animator_cmd = AnimatorCommand(orchestrator)
            animator_cmd.run_pipeline()
    except (KeyError, OSError, RuntimeError, TypeError, ValueError) as e:
        _exit(f"Execution failed: {e}")


# ── System ──────────────────────────────────────────────────────────


def _cmd_system(args: list[str]) -> None:
    from modules.system.src.root_system_container import SystemContainer

    if len(args) < 1:
        _exit("Usage: system <config get|load|save|status|jobs> [args]")

    subcommand = args[0]
    container = SystemContainer()
    orchestrator = container.orchestrator

    try:
        if subcommand == "config":
            if len(args) < 2:
                _exit("Usage: system config <get|load|save> [args]")
            config_sub = args[1]
            from modules.cli.src.surface_cli_system_command import SystemCommand

            cmd = SystemCommand(orchestrator)
            if config_sub == "get" and len(args) >= 3:
                cmd.run_config_get(args[2])
            elif config_sub == "load":
                cmd.run_config_load()
            elif config_sub == "save" and len(args) >= 4:
                cmd.run_config_save(args[2], args[3])
            else:
                _exit("Usage: system config <get|load|save> [args]")
        elif subcommand == "status":
            from modules.cli.src.surface_cli_system_command import SystemCommand

            cmd = SystemCommand(orchestrator)
            cmd.run_status()
        elif subcommand == "jobs":
            from modules.cli.src.surface_cli_system_command import SystemCommand

            cmd = SystemCommand(orchestrator)
            cmd.run_jobs()
        else:
            _exit(
                f"Unknown system subcommand: {subcommand}\nAvailable: config, status, jobs"
            )
    except (KeyError, OSError, RuntimeError, TypeError, ValueError) as e:
        _exit(f"Execution failed: {e}")


# ── Compositor ───────────────────────────────────────────────────────


def _cmd_compositor(args: list[str]) -> None:
    if len(args) < 2:
        _exit(
            "Usage: compositor <compose|load|info> <file.psd> [--output out.mp4] [--gpu]"
        )

    subcommand, file_path_str = args[0], args[1]
    _require_file(file_path_str)

    # Parse optional flags
    output_path = "./output.mp4"
    i = 2
    while i < len(args):
        if args[i] == "--output" and i + 1 < len(args):
            output_path = args[i + 1]
            i += 2
        elif args[i] == "--gpu":
            i += 1
        else:
            i += 1

    try:
        if subcommand == "compose":
            from pathlib import Path

            from modules.compositor.src.agent_compositor_orchestrator import (
                CompositorOrchestrator,
            )

            output = Path(output_path).expanduser().resolve()
            work_dir = output.parent / f".{output.stem}-work"
            result = CompositorOrchestrator().render(
                Path(file_path_str), output, work_dir
            )
            print(
                f"Rendered {result.total_frames} frames at {result.fps:g} FPS to {result.video_path}"
            )
            return

        from modules.compositor.src.agent_compositor_orchestrator import (
            CompositorContainer,
        )

        container = CompositorContainer()
        orchestrator = container.orchestrator
        if subcommand == "load":
            from modules.cli.src.surface_cli_compositor_command import CompositorCommand

            cmd = CompositorCommand(orchestrator)
            cmd.run_load(file_path_str)
        elif subcommand == "info":
            from modules.cli.src.surface_cli_compositor_command import CompositorCommand

            cmd = CompositorCommand(orchestrator)
            cmd.run_info(file_path_str)
        else:
            _exit(
                f"Unknown compositor subcommand: {subcommand}\nAvailable: compose, load, info"
            )
    except (KeyError, OSError, RuntimeError, TypeError, ValueError) as e:
        _exit(f"Execution failed: {e}")


# ── Main ─────────────────────────────────────────────────────────────


def main() -> None:
    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help"):
        print(USAGE)
        sys.exit(0)

    command = args[0]

    if command == "scripting":
        _cmd_scripting(args[1:])
    elif command == "animator":
        _cmd_animator(args[1:])
    elif command == "compositor":
        _cmd_compositor(args[1:])
    elif command == "system":
        _cmd_system(args[1:])
    elif os.path.exists(command) and command.lower().endswith((".psd", ".psb", ".pdd")):
        # Default: PSD file → run full pipeline
        _cmd_animator([command])
    else:
        _exit(f"Unknown command: {command}\n\n{USAGE}")


if __name__ == "__main__":
    main()

"""
Purpose: CLI main entry point — parses sys.argv and dispatches to CLI commands.
"""

import sys
from modules.cli.src.root_cli_container import CliContainer
from modules.cli.src.surface_cli_command import CliCommand
from modules.cli.src.taxonomy_cli_vo import CliArgumentsVO


def main():
    """Main CLI entry point."""
    args = sys.argv[1:]
    import os
    import json

    # Helper function to run the full scripting + animator pipeline
    def run_full_pipeline(psd_path_str: str) -> dict:
        from modules.scripting.src.root_scripting_container import ScriptingContainer
        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO
        from modules.animator.src.root_animator_container import AnimatorContainer
        from modules.shared.src.common.taxonomy_common_vo import FilePath

        # 1. Run Scripting Pipeline
        scripting_container = ScriptingContainer()
        scripting_cmd = scripting_container.command
        scripting_res = scripting_cmd.run_pipeline(PsdFilePathVO(value=psd_path_str))
        if not scripting_res.get("success"):
            raise RuntimeError(f"Scripting pipeline failed: {scripting_res.get('error')}")

        written_manifest_path = scripting_res["manifest"].value

        # 2. Read Scripting Manifest
        animator_container = AnimatorContainer()
        manifest_reader = animator_container.manifest_reader
        manifest_writer = animator_container.manifest_writer

        compositor_manifest = manifest_reader.read_manifest(written_manifest_path)

        # 3. Generate Animator Manifest
        animator_manifest = manifest_writer.generate_manifest(compositor_manifest)

        # 4. Save Animator Manifest
        saved_path = manifest_writer.save_manifest(animator_manifest, psd_path=psd_path_str)

        return {
            "success": True,
            "scripting_manifest": written_manifest_path,
            "animator_manifest": saved_path.value,
        }

    # 1. Subcommand: scripting
    if args and args[0] == "scripting":
        from modules.scripting.src.root_scripting_container import ScriptingContainer
        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO

        if len(args) < 3:
            print("Usage: python modules/root_cli_main_entry.py scripting [parse|classify|validate|run-pipeline] <file_path>")
            sys.exit(1)

        subcommand = args[1]
        file_path_str = args[2]

        if not os.path.exists(file_path_str):
            print(f"Error: File not found: {file_path_str}")
            sys.exit(1)

        file_path = PsdFilePathVO(value=file_path_str)
        container = ScriptingContainer()
        cmd = container.command

        try:
            if subcommand == "parse":
                res = cmd.run_parse(file_path)
            elif subcommand == "classify":
                res = cmd.run_classify(file_path)
            elif subcommand == "validate":
                res = cmd.run_validate(file_path)
            elif subcommand == "run-pipeline":
                res = cmd.run_pipeline(file_path)
            else:
                print(f"Unknown scripting subcommand: {subcommand}")
                print("Available subcommands: parse, classify, validate, run-pipeline")
                sys.exit(1)

            print(json.dumps(res, indent=2, default=str))
            sys.exit(0 if res.get("success") else 1)
        except Exception as e:
            print(f"Execution failed: {e}")
            sys.exit(1)

    # 2. Subcommand: animator
    elif args and args[0] == "animator":
        if len(args) < 2:
            print("Usage: python modules/root_cli_main_entry.py animator <file_path>")
            sys.exit(1)

        file_path_str = args[1]
        if not os.path.exists(file_path_str):
            print(f"Error: File not found: {file_path_str}")
            sys.exit(1)

        try:
            # If it's already a scripting manifest json, we parse it directly
            if file_path_str.endswith(".json") and "scripting-manifest" in os.path.basename(file_path_str):
                from modules.animator.src.root_animator_container import AnimatorContainer
                from modules.shared.src.common.taxonomy_common_vo import FilePath

                animator_container = AnimatorContainer()
                manifest_reader = animator_container.manifest_reader
                manifest_writer = animator_container.manifest_writer

                compositor_manifest = manifest_reader.read_manifest(FilePath(value=file_path_str))
                animator_manifest = manifest_writer.generate_manifest(compositor_manifest)
                
                # Extract psd_path from the manifest to preserve original naming if possible
                psd_path = compositor_manifest.psd_path or file_path_str
                saved_path = manifest_writer.save_manifest(animator_manifest, psd_path=psd_path)
                res = {
                    "success": True,
                    "animator_manifest": saved_path.value,
                }
            else:
                # It is a PSD file path, run the full pipeline
                res = run_full_pipeline(file_path_str)

            print(json.dumps(res, indent=2, default=str))
            sys.exit(0)
        except Exception as e:
            print(f"Execution failed: {e}")
            sys.exit(1)

    # 3. Default Fallback when running: psd-timelapse <path>
    elif args and os.path.exists(args[0]) and args[0].lower().endswith((".psd", ".psb", ".pdd")):
        try:
            res = run_full_pipeline(args[0])
            print(json.dumps(res, indent=2, default=str))
            sys.exit(0)
        except Exception as e:
            print(f"Execution failed: {e}")
            sys.exit(1)

    container = CliContainer()
    command = CliCommand(container.orchestrator)

    result = command.run(CliArgumentsVO(args))

    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()

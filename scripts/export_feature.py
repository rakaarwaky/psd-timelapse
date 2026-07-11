#!/usr/bin/env python3
"""Export a selected feature module into a single consolidated Markdown file.

The output includes the module's own source, its pyproject.toml, and any shared
module dependencies transitively reachable through `modules.shared.src...` import paths.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

PYPROJECT_TOML = "pyproject.toml"
VERSION_PATTERN = re.compile(
    r'(?m)^\[project\].*?^version\s*=\s*"([^"]+)"', re.MULTILINE | re.DOTALL
)
WORKSPACE_VERSION_PATTERN = re.compile(
    r"(?m)^\[project\].*?version\.workspace\s*=\s*true", re.MULTILINE | re.DOTALL
)
DECL_PATTERN = re.compile(r"^\s*(class|def)\s+(\w+)", re.MULTILINE)

# Sanitize version strings to a safe filename fragment (CWE-22 mitigation).
SAFE_VERSION_CHARS = re.compile(r"[^0-9A-Za-z.\-]")

# Workspace-level documentation files to embed at the top of every export.
WORKSPACE_DOCS = [
    "MIGRATION_PYTHON.md",
    "ARCHITECTURE.md",
    "AGENTS.md",
    "PRD.md",
    "README.md",
    "RULES_AES.md",
]


def resolve_workspace() -> tuple[Path, Path, Path]:
    """Return (workspace_root, modules_dir, docs_finding_dir). Exit on missing modules/."""
    workspace_root = Path(__file__).resolve().parent.parent
    modules_dir = workspace_root / "modules"
    docs_finding_dir = workspace_root / ".agents" / "finding"

    if not modules_dir.exists():
        print(f"Error: 'modules' directory not found at {modules_dir}", file=sys.stderr)
        sys.exit(1)
    return workspace_root, modules_dir, docs_finding_dir


def list_modules(modules_dir: Path) -> list[str]:
    """Sorted list of module directory names that contain a pyproject.toml."""
    modules = []
    for entry in modules_dir.iterdir():
        if entry.is_dir() and (entry / PYPROJECT_TOML).exists():
            modules.append(entry.name)
    return sorted(modules)


def prompt_module(modules: list[str]) -> str:
    """Show numbered list, prompt for selection, return the chosen module name."""
    print("Available modules:")
    for i, name in enumerate(modules, 1):
        print(f"{i:2d}) {name}")
    print()

    while True:
        try:
            choice = input(
                f"Select a module (1-{len(modules)}) or 'q' to quit: "
            ).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            sys.exit(0)

        if choice.lower() == "q":
            print("Exiting.")
            sys.exit(0)

        try:
            idx = int(choice) - 1
        except ValueError:
            print("Error: Invalid input. Please enter a valid number or 'q'.")
            continue

        if 0 <= idx < len(modules):
            return modules[idx]
        print(f"Error: Please choose a number between 1 and {len(modules)}.")


def read_module_version(module_path: Path, fallback: str = "0.1.0") -> str:
    pyproject_toml_path = module_path / PYPROJECT_TOML
    if not pyproject_toml_path.exists():
        return fallback

    try:
        content = pyproject_toml_path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        print(
            f"Warning: Could not read {pyproject_toml_path} ({e}). Defaulting to {fallback}."
        )
        return fallback

    if WORKSPACE_VERSION_PATTERN.search(content):
        print(f"Note: Using workspace version for {module_path.name}")
        return "workspace"

    in_project = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped == "[project]":
            in_project = True
            continue
        if stripped.startswith("[") and in_project:
            in_project = False
            continue
        if in_project:
            match = re.match(r'^version\s*=\s*"([^"]+)"', stripped)
            if match:
                return match.group(1)

    return fallback


def sanitize_version(version: str) -> str:
    """CWE-22: strip any character that could escape the .agents/finding directory."""
    safe = SAFE_VERSION_CHARS.sub("_", version)
    return safe or "0.0.0"


def index_shared_module(
    shared_src_dir: Path,
) -> tuple[dict[str, list[Path]], dict[str, list[Path]]]:
    module_to_files: dict[str, list[Path]] = {}
    symbol_to_files: dict[str, list[Path]] = {}

    if not shared_src_dir.exists():
        print(
            "Warning: 'modules/shared/src' directory not found. Shared dependencies cannot be resolved."
        )
        return module_to_files, symbol_to_files

    print("Indexing shared module for resolving dependencies...")
    for f in shared_src_dir.rglob("*.py"):
        if "__pycache__" in f.parts:
            continue
        if f.name == "__init__.py":
            mod_name = f.parent.name.replace("-", "_")
        else:
            mod_name = f.stem.replace("-", "_")
        module_to_files.setdefault(mod_name, []).append(f)

        try:
            content = f.read_text(encoding="utf-8", errors="replace")
        except OSError as e:
            print(f"Warning: Failed to index file {f} ({e})")
            continue

        for match in DECL_PATTERN.finditer(content):
            decl_name = match.group(2)
            symbol_to_files.setdefault(decl_name, []).append(f)

    return module_to_files, symbol_to_files


def resolve_dependency_files(
    components: list[str],
    module_to_files: dict[str, list[Path]],
    symbol_to_files: dict[str, list[Path]],
) -> set[Path]:
    resolved: set[Path] = set()
    for comp in components:
        if comp in module_to_files:
            files = module_to_files[comp]
            if len(files) == 1:
                resolved.add(files[0])
            else:
                scored = _score_files(files, components)
                scored.sort(key=lambda item: item[0], reverse=True)
                if scored and scored[0][0] > 0:
                    best_score = scored[0][0]
                    resolved.update(f for score, f in scored if score == best_score)
                else:
                    resolved.add(files[0])

        if comp in symbol_to_files:
            files = symbol_to_files[comp]
            if len(files) == 1:
                resolved.add(files[0])
            else:
                scored = _score_files(files, components)
                scored.sort(key=lambda item: item[0], reverse=True)
                if scored and scored[0][0] > 0:
                    best_score = scored[0][0]
                    resolved.update(f for score, f in scored if score == best_score)
                else:
                    resolved.add(files[0])
    return resolved


def _score_files(files: list[Path], components: list[str]) -> list[tuple[int, Path]]:
    scored: list[tuple[int, Path]] = []
    for f in files:
        f_parts = [p.replace("-", "_") for p in f.parts]
        score = 0
        for i, c in enumerate(components):
            if c in f_parts:
                score += len(components) - i
        scored.append((score, f))
    return scored


def collect_module_files(module_path: Path) -> set[Path]:
    files: set[Path] = set()
    src_dir = module_path / "src"
    important_files = {
        PYPROJECT_TOML,
        "build.py",
        "README.md",
        "FRD.md",
        "LICENSE",
        "LICENSE-MIT",
        "LICENSE-APACHE",
    }

    for f in module_path.iterdir():
        if f.is_file() and f.name in important_files:
            files.add(f)

    if src_dir.exists():
        for f in src_dir.rglob("*"):
            if f.is_file() and "__pycache__" not in f.parts:
                files.add(f)

    return files


def collect_workspace_docs(workspace_root: Path) -> list[Path]:
    """Return workspace-level documentation files that exist."""
    docs: list[Path] = []
    for name in WORKSPACE_DOCS:
        p = workspace_root / name
        if p.is_file():
            docs.append(p)
    return docs


def add_shared_feature_dir(
    files: set[Path],
    shared_src_dir: Path,
    feature_name: str,
) -> None:
    """Add modules/shared/src/<feature>/**/*.py when the per-feature folder exists."""
    for name in (feature_name, feature_name.replace("_", "-"), feature_name.replace("-", "_")):
        feature_dir = shared_src_dir / name
        if feature_dir.exists() and feature_dir.is_dir():
            for f in feature_dir.rglob("*.py"):
                if f.is_file() and "__pycache__" not in f.parts:
                    files.add(f)
            break


def extract_shared_imports(content: str) -> set[str]:
    components: set[str] = set()
    # Pattern 1: from modules.shared.src.xyz import abc, def
    pattern1 = re.compile(
        r"from\s+modules\.shared\.src\.([a-zA-Z0-9_.]+)\s+import\s+([a-zA-Z0-9_,\s()]+)"
    )
    for match in pattern1.finditer(content):
        path_str = match.group(1)
        components.update(path_str.split("."))
        names_str = match.group(2)
        names_str = names_str.replace("(", "").replace(")", "").replace("\n", "")
        for name in names_str.split(","):
            name = name.strip()
            if name and not name.startswith("as "):
                if " as " in name:
                    name = name.split(" as ")[0].strip()
                components.add(name)

    # Pattern 2: import modules.shared.src.xyz
    pattern2 = re.compile(r"import\s+modules\.shared\.src\.([a-zA-Z0-9_.]+)")
    for match in pattern2.finditer(content):
        path_str = match.group(1)
        if " as " in path_str:
            path_str = path_str.split(" as ")[0].strip()
        components.update(path_str.split("."))

    return components


def resolve_and_add_shared_imports(
    files: set[Path],
    module_to_files: dict[str, list[Path]],
    symbol_to_files: dict[str, list[Path]],
) -> None:
    print("Scanning source files for imported shared dependencies...")
    scanned: set[Path] = set()
    while True:
        current_files = list(files)
        new_files = set()
        for f in current_files:
            if f.suffix != ".py" or f in scanned:
                continue
            scanned.add(f)
            try:
                content = f.read_text(encoding="utf-8", errors="replace")
            except OSError as e:
                print(f"Warning: Failed to read file {f} for dependency analysis ({e})")
                continue
            
            components = extract_shared_imports(content)
            if components:
                resolved = resolve_dependency_files(list(components), module_to_files, symbol_to_files)
                for rf in resolved:
                    if rf not in files and "__pycache__" not in rf.parts:
                        new_files.add(rf)
        if not new_files:
            break
        files.update(new_files)


def run_lint_scan(workspace_root: Path, module_path: Path) -> str:
    import shutil

    cli_bin = shutil.which("lint-arwaky-cli")
    if not cli_bin:
        candidates = [
            workspace_root / ".venv" / "bin" / "lint-arwaky-cli",
            workspace_root / ".venv" / "Scripts" / "lint-arwaky-cli.exe",
            Path(os.path.expanduser("~/.cargo/bin/lint-arwaky-cli")),
        ]
        for candidate in candidates:
            if candidate.exists():
                cli_bin = str(candidate)
                break

    if not cli_bin:
        print("Warning: lint-arwaky-cli not found. Run install.local.sh first.")
        return ""

    try:
        result = subprocess.run(
            [cli_bin, "scan", str(module_path)],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=str(workspace_root),
        )
        output = result.stdout + result.stderr
        lines = [line.rstrip() for line in output.splitlines() if line.strip()]
        return "\n".join(lines) if lines else ""
    except subprocess.TimeoutExpired:
        print("Warning: lint scan timed out after 120s.")
        return ""
    except OSError as e:
        print(f"Warning: Failed to run lint scan ({e}).")
        return ""


def write_markdown(
    output_path: Path,
    sorted_files: list[Path],
    workspace_root: Path,
    selected_module: str,
    safe_version: str,
    lint_output: str,
    workspace_docs: list[Path] | None = None,
) -> None:
    with open(output_path, "w", encoding="utf-8") as out:
        out.write(f"# Module: {selected_module} (v{safe_version})\n\n")
        out.write(
            f"This document contains the source code for feature module `{selected_module}` "
        )
        out.write(
            "along with its corresponding and imported definitions from the `shared` module.\n\n"
        )

        if lint_output:
            out.write("## Problem Statement\n\n")
            out.write(
                "The following issues were detected by `lint-arwaky-cli scan`:\n\n"
            )
            out.write("```\n")
            out.write(lint_output)
            if not lint_output.endswith("\n"):
                out.write("\n")
            out.write("```\n\n")
            out.write("---\n\n")

        if workspace_docs:
            out.write("## Workspace Documentation\n\n")
            for doc in workspace_docs:
                rel = doc.relative_to(workspace_root)
                out.write(f"### {rel}\n\n")
                try:
                    content = doc.read_text(encoding="utf-8", errors="replace")
                    out.write(content)
                    if not content.endswith("\n"):
                        out.write("\n")
                except OSError as e:
                    out.write(f"/* Error reading file: {e} */\n")
                out.write("\n---\n\n")

        out.write("## File List\n\n")
        for f in sorted_files:
            if "__pycache__" in f.parts:
                continue
            rel = f.relative_to(workspace_root)
            out.write(f"- [{rel}]({f.as_uri()})\n")
        out.write("\n---\n\n")

        for f in sorted_files:
            if "__pycache__" in f.parts:
                continue
            rel = f.relative_to(workspace_root)
            out.write(f"## File: {rel}\n\n")
            lang = _language_for(f)
            out.write(f"```{lang}\n")
            try:
                content = f.read_text(encoding="utf-8", errors="replace")
                escaped = content.replace("```", "``` `")
                out.write(escaped)
                if not content.endswith("\n"):
                    out.write("\n")
            except OSError as e:
                out.write(f"/* Error reading file: {e} */\n")
            out.write("```\n\n---\n\n")


def _language_for(path: Path) -> str:
    """Pick a fenced-code-block language identifier based on file extension."""
    if path.name == PYPROJECT_TOML:
        return "toml"
    if path.suffix == ".py":
        return "python"
    if path.suffix in (".js", ".ts"):
        return "javascript"
    return "python"


def main() -> None:
    while True:
        print("\n=== Lint Arwaky Feature Exporter ===")

        workspace_root, modules_dir, docs_finding_dir = resolve_workspace()

        modules = list_modules(modules_dir)
        if not modules:
            print(
                "Error: No modules found in 'modules' directory.", file=sys.stderr
            )
            sys.exit(1)

        selected_module = prompt_module(modules)
        print(f"\nProcessing module: {selected_module}...")

        module_path = modules_dir / selected_module
        version = read_module_version(module_path)
        safe_version = sanitize_version(version)
        print(f"Version resolved: {version} (filename-safe: {safe_version})")

        shared_src_dir = modules_dir / "shared" / "src"
        module_to_files, symbol_to_files = index_shared_module(shared_src_dir)

        files_to_export = collect_module_files(module_path)
        add_shared_feature_dir(files_to_export, shared_src_dir, selected_module)
        resolve_and_add_shared_imports(files_to_export, module_to_files, symbol_to_files)

        workspace_docs = collect_workspace_docs(workspace_root)
        if workspace_docs:
            print(f"Embedding {len(workspace_docs)} workspace doc(s).")

        print("Running lint-arwaky-cli scan...")
        lint_output = run_lint_scan(workspace_root, module_path)
        if lint_output:
            print("Lint scan completed.")
        else:
            print("No lint output (clean or scan failed).")

        docs_finding_dir.mkdir(parents=True, exist_ok=True)
        output_filename = f"{selected_module}_v{safe_version}.md"
        output_path = docs_finding_dir / output_filename

        print(f"Writing export to {output_path}...")
        sorted_files = sorted(files_to_export)
        write_markdown(
            output_path,
            sorted_files,
            workspace_root,
            selected_module,
            safe_version,
            lint_output,
            workspace_docs,
        )

        print(f"\nSuccess! Consolidated markdown file created: {output_path}")

        try:
            again = input("\nExport another module? (y/n): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break
        if again != "y":
            break

    print("Done.")


if __name__ == "__main__":
    main()

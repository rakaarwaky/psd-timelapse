#!/usr/bin/env python3
"""Export a selected feature module into a single consolidated Markdown file.

The output includes the module's own source, its pyproject.toml, and any shared
module dependencies transitively reachable through `modules.shared.src...` import paths.
"""

import os
import re
import shutil

# subprocess drives the pinned local lint scanner via argument lists (no shell)
import subprocess  # nosec B404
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
SHARED_FROM_IMPORT_PATTERN = re.compile(
    r"from\s+modules\.shared\.src\.([a-zA-Z0-9_.]+)\s+import\s+([a-zA-Z0-9_,\s()]+)"
)
SHARED_PLAIN_IMPORT_PATTERN = re.compile(r"import\s+modules\.shared\.src\.([a-zA-Z0-9_.]+)")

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


def _read_module_choice(limit: int) -> str:
    """Read one raw selection; exit cleanly on quit, EOF, or interrupt."""
    try:
        raw = input(f"Select a module (1-{limit}) or 'q' to quit: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nExiting.")
        sys.exit(0)
    if raw.lower() == "q":
        print("Exiting.")
        sys.exit(0)
    return raw


def _parse_module_choice(raw: str, limit: int) -> int | None:
    """Translate one raw selection into a zero-based index or None."""
    try:
        index = int(raw) - 1
    except ValueError:
        print("Error: Invalid input. Please enter a valid number or 'q'.")
        return None
    if 0 <= index < limit:
        return index
    print(f"Error: Please choose a number between 1 and {limit}.")
    return None


def prompt_module(modules: list[str]) -> str:
    """Show numbered list, prompt for selection, return the chosen module name."""
    print("Available modules:")
    for i, name in enumerate(modules, 1):
        print(f"{i:2d}) {name}")
    print()

    limit = len(modules)
    while True:
        choice = _parse_module_choice(_read_module_choice(limit), limit)
        if choice is not None:
            return modules[choice]


def read_module_version(module_path: Path, fallback: str = "0.1.0") -> str:
    """Return the module version declared in its pyproject [project] table."""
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
    match = VERSION_PATTERN.search(content)
    return match.group(1) if match else fallback


def sanitize_version(version: str) -> str:
    """CWE-22: strip any character that could escape the .agents/finding directory."""
    safe = SAFE_VERSION_CHARS.sub("_", version)
    return safe or "0.0.0"


def _module_name_of(path: Path) -> str:
    """Derive the importable module name for one indexed Python file."""
    if path.name == "__init__.py":
        return path.parent.name.replace("-", "_")
    return path.stem.replace("-", "_")


def _index_symbols(path: Path, symbol_to_files: dict[str, list[Path]]) -> None:
    """Append the class/def symbols declared in one file to the index."""
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        print(f"Warning: Failed to index file {path} ({e})")
        return
    for match in DECL_PATTERN.finditer(content):
        symbol_to_files.setdefault(match.group(2), []).append(path)


def index_shared_module(
    shared_src_dir: Path,
) -> tuple[dict[str, list[Path]], dict[str, list[Path]]]:
    """Index shared module files by module name and by declared symbol."""
    module_to_files: dict[str, list[Path]] = {}
    symbol_to_files: dict[str, list[Path]] = {}

    if not shared_src_dir.exists():
        print(
            "Warning: 'modules/shared/src' directory not found. "
            "Shared dependencies cannot be resolved."
        )
        return module_to_files, symbol_to_files

    print("Indexing shared module for resolving dependencies...")
    for f in shared_src_dir.rglob("*.py"):
        if "__pycache__" in f.parts:
            continue
        module_to_files.setdefault(_module_name_of(f), []).append(f)
        _index_symbols(f, symbol_to_files)

    return module_to_files, symbol_to_files


def resolve_dependency_files(
    components: list[str],
    module_to_files: dict[str, list[Path]],
    symbol_to_files: dict[str, list[Path]],
) -> set[Path]:
    """Resolve import components to concrete files via module and symbol indexes."""
    resolved: set[Path] = set()
    for comp in components:
        resolved.update(_resolve_single_component(comp, module_to_files, components))
        resolved.update(_resolve_single_component(comp, symbol_to_files, components))
    return resolved


def _resolve_single_component(
    comp: str,
    lookup: dict[str, list[Path]],
    components: list[str],
) -> set[Path]:
    """Resolve a single import component to its file(s) from a lookup dictionary."""
    files = lookup.get(comp)
    if not files:
        return set()
    if len(files) == 1:
        return {files[0]}
    return _highest_scored_files(files, components)


def _highest_scored_files(files: list[Path], components: list[str]) -> set[Path]:
    """Return files sharing the best path-overlap score, else the first file."""
    scored = sorted(
        _score_files(files, components), key=lambda item: item[0], reverse=True
    )
    if not scored or scored[0][0] <= 0:
        return {files[0]}
    best_score = scored[0][0]
    return {f for score, f in scored if score == best_score}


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


def _collect_source_files(src_dir: Path) -> set[Path]:
    """Collect every file beneath src/, skipping cache folders."""
    if not src_dir.exists():
        return set()
    return {
        f for f in src_dir.rglob("*") if f.is_file() and "__pycache__" not in f.parts
    }


def collect_module_files(module_path: Path) -> set[Path]:
    """Gather metadata documents and all sources for one feature module."""
    important_files = {
        PYPROJECT_TOML,
        "build.py",
        "README.md",
        "FRD.md",
        "LICENSE",
        "LICENSE-MIT",
        "LICENSE-APACHE",
    }
    top_level = {
        f for f in module_path.iterdir() if f.is_file() and f.name in important_files
    }
    return top_level | _collect_source_files(module_path / "src")


def collect_workspace_docs(workspace_root: Path) -> list[Path]:
    """Return workspace-level documentation files that exist."""
    docs: list[Path] = []
    for name in WORKSPACE_DOCS:
        p = workspace_root / name
        if p.is_file():
            docs.append(p)
    return docs


def _feature_dir_candidates(feature_name: str) -> tuple[str, str, str]:
    """Return the naming variants shared feature folders may use."""
    return (
        feature_name,
        feature_name.replace("_", "-"),
        feature_name.replace("-", "_"),
    )


def _existing_feature_dir(shared_src_dir: Path, feature_name: str) -> Path | None:
    """Return the first existing shared feature folder variant, if any."""
    for name in _feature_dir_candidates(feature_name):
        candidate = shared_src_dir / name
        if candidate.is_dir():
            return candidate
    return None


def add_shared_feature_dir(
    files: set[Path],
    shared_src_dir: Path,
    feature_name: str,
) -> None:
    """Add modules/shared/src/<feature>/**/*.py when the per-feature folder exists."""
    directory = _existing_feature_dir(shared_src_dir, feature_name)
    if directory is None:
        return
    files.update(
        f for f in directory.rglob("*.py") if f.is_file() and "__pycache__" not in f.parts
    )


def _names_from_from_import(names_str: str) -> set[str]:
    """Extract imported symbol names from a parenthesised import clause."""
    flattened = names_str.replace("(", "").replace(")", "").replace("\n", "")
    names: set[str] = set()
    for name in flattened.split(","):
        name = name.strip()
        if not name or name.startswith("as "):
            continue
        if " as " in name:
            name = name.split(" as ")[0].strip()
        names.add(name)
    return names


def _alias_free(path_str: str) -> str:
    """Drop any ``as`` alias suffix from an imported dotted path."""
    if " as " in path_str:
        return path_str.split(" as ")[0].strip()
    return path_str


def extract_shared_imports(content: str) -> set[str]:
    """Extract resolvable component names from modules.shared.src imports."""
    components: set[str] = set()
    for match in SHARED_FROM_IMPORT_PATTERN.finditer(content):
        components.update(match.group(1).split("."))
        components.update(_names_from_from_import(match.group(2)))
    for match in SHARED_PLAIN_IMPORT_PATTERN.finditer(content):
        components.update(_alias_free(match.group(1)).split("."))
    return components


def _read_text_safe(path: Path) -> str | None:
    """Read file text, warning instead of raising on OS errors."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        print(f"Warning: Failed to read file {path} for dependency analysis ({e})")
        return None


def _unscanned_python_components(path: Path, scanned: set[Path]) -> set[str]:
    """Mark one file scanned and return its shared import components."""
    if path in scanned or path.suffix != ".py":
        return set()
    scanned.add(path)
    content = _read_text_safe(path)
    if content is None:
        return set()
    return extract_shared_imports(content)


def _new_dependencies(
    files: set[Path],
    scanned: set[Path],
    module_to_files: dict[str, list[Path]],
    symbol_to_files: dict[str, list[Path]],
) -> set[Path]:
    """Resolve shared dependencies referenced by every unscanned Python file."""
    resolved: set[Path] = set()
    for f in files:
        components = _unscanned_python_components(f, scanned)
        if components:
            resolved.update(
                resolve_dependency_files(
                    list(components), module_to_files, symbol_to_files
                )
            )
    return resolved


def resolve_and_add_shared_imports(
    files: set[Path],
    module_to_files: dict[str, list[Path]],
    symbol_to_files: dict[str, list[Path]],
) -> None:
    """Transitively append shared-module dependencies until the set is stable."""
    print("Scanning source files for imported shared dependencies...")
    scanned: set[Path] = set()
    while True:
        discovered = _new_dependencies(
            files, scanned, module_to_files, symbol_to_files
        ) - files
        if not discovered:
            break
        files.update(discovered)


def _lint_binary(workspace_root: Path) -> str | None:
    """Locate lint-arwaky-cli on PATH or in known install locations."""
    located = shutil.which("lint-arwaky-cli")
    if located:
        return located
    candidates = [
        workspace_root / ".venv" / "bin" / "lint-arwaky-cli",
        workspace_root / ".venv" / "Scripts" / "lint-arwaky-cli.exe",
        Path(os.path.expanduser("~/.cargo/bin/lint-arwaky-cli")),
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def _normalized_output(result: subprocess.CompletedProcess[str]) -> str:
    """Join stdout/stderr into trimmed, non-empty lines."""
    lines = [
        line.rstrip() for line in (result.stdout + result.stderr).splitlines()
        if line.strip()
    ]
    return "\n".join(lines) if lines else ""


def run_lint_scan(workspace_root: Path, module_path: Path) -> str:
    """Run lint-arwaky-cli for one module and return normalized output."""
    cli_bin = _lint_binary(workspace_root)
    if not cli_bin:
        print("Warning: lint-arwaky-cli not found. Run install.local.sh first.")
        return ""
    try:
        # cli_bin resolves from PATH/workspace install locations; argument list form
        result = subprocess.run(
            # nosec B603
            [cli_bin, "scan", str(module_path)],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=str(workspace_root),
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("Warning: lint scan timed out after 120s.")
        return ""
    except OSError as e:
        print(f"Warning: Failed to run lint scan ({e}).")
        return ""
    return _normalized_output(result)


def _write_header(out, selected_module: str, safe_version: str) -> None:
    """Write the document title and introduction."""
    out.write(f"# Module: {selected_module} (v{safe_version})\n\n")
    out.write(
        f"This document contains the source code for feature module `{selected_module}` "
    )
    out.write(
        "along with its corresponding and imported definitions from the `shared` module.\n\n"
    )


def _write_lint_section(out, lint_output: str) -> None:
    """Embed the lint-arwaky scan report when present."""
    if not lint_output:
        return
    out.write("## Problem Statement\n\n")
    out.write("The following issues were detected by `lint-arwaky-cli scan`:\n\n")
    out.write("```\n")
    out.write(lint_output)
    if not lint_output.endswith("\n"):
        out.write("\n")
    out.write("```\n\n---\n\n")


def _write_docs_section(out, workspace_root: Path, workspace_docs: list[Path]) -> None:
    """Embed workspace documentation files under a dedicated heading."""
    if not workspace_docs:
        return
    out.write("## Workspace Documentation\n\n")
    for doc in workspace_docs:
        rel = doc.relative_to(workspace_root)
        out.write(f"### {rel}\n\n")
        content = _read_text_safe(doc)
        if content is None:
            out.write("/* Error reading file */\n")
        else:
            out.write(content)
            if not content.endswith("\n"):
                out.write("\n")
        out.write("\n---\n\n")


def _exportable_files(sorted_files: list[Path]) -> list[Path]:
    """Filter cache folders out of the ordered export list."""
    return [f for f in sorted_files if "__pycache__" not in f.parts]


def _write_file_list(out, workspace_root: Path, sorted_files: list[Path]) -> None:
    """Write the linked table of exported files."""
    out.write("## File List\n\n")
    for f in _exportable_files(sorted_files):
        rel = f.relative_to(workspace_root)
        out.write(f"- [{rel}]({f.as_uri()})\n")
    out.write("\n---\n\n")


def _write_file_bodies(out, workspace_root: Path, sorted_files: list[Path]) -> None:
    """Write every exported file inside a fenced code block."""
    for f in _exportable_files(sorted_files):
        rel = f.relative_to(workspace_root)
        out.write(f"## File: {rel}\n\n")
        out.write(f"```{_language_for(f)}\n")
        content = _read_text_safe(f)
        if content is None:
            out.write("/* Error reading file */\n")
        else:
            out.write(content.replace("```", "``` `"))
            if not content.endswith("\n"):
                out.write("\n")
        out.write("```\n\n---\n\n")


def write_markdown(
    output_path: Path,
    sorted_files: list[Path],
    workspace_root: Path,
    selected_module: str,
    safe_version: str,
    lint_output: str,
    workspace_docs: list[Path] | None = None,
) -> None:
    """Render the consolidated Markdown export for one module."""
    with open(output_path, "w", encoding="utf-8") as out:
        _write_header(out, selected_module, safe_version)
        _write_lint_section(out, lint_output)
        _write_docs_section(out, workspace_root, workspace_docs or [])
        _write_file_list(out, workspace_root, sorted_files)
        _write_file_bodies(out, workspace_root, sorted_files)


def _language_for(path: Path) -> str:
    """Pick a fenced-code-block language identifier based on file extension."""
    if path.name == PYPROJECT_TOML:
        return "toml"
    if path.suffix == ".py":
        return "python"
    if path.suffix in (".js", ".ts"):
        return "javascript"
    return "python"


def _resolve_export_target(
    docs_finding_dir: Path,
    selected_module: str,
    safe_version: str,
) -> Path:
    """Prepare the finding directory and return the export file path."""
    docs_finding_dir.mkdir(parents=True, exist_ok=True)
    return docs_finding_dir / f"{selected_module}_v{safe_version}.md"


def _export_once() -> None:
    """Run one interactive export cycle for a user-selected module."""
    print("\n=== Lint Arwaky Feature Exporter ===")
    workspace_root, modules_dir, docs_finding_dir = resolve_workspace()

    modules = list_modules(modules_dir)
    if not modules:
        print("Error: No modules found in 'modules' directory.", file=sys.stderr)
        sys.exit(1)

    selected_module = prompt_module(modules)
    print(f"\nProcessing module: {selected_module}...")

    module_path = modules_dir / selected_module
    version = read_module_version(module_path)
    safe_version = sanitize_version(version)
    print(f"Version resolved: {version} (filename-safe: {safe_version})")

    files_to_export = _collect_export_set(modules_dir, module_path, selected_module)
    workspace_docs = collect_workspace_docs(workspace_root)
    if workspace_docs:
        print(f"Embedding {len(workspace_docs)} workspace doc(s).")

    print("Running lint-arwaky-cli scan...")
    lint_output = run_lint_scan(workspace_root, module_path)
    print(
        "Lint scan completed."
        if lint_output
        else "No lint output (clean or scan failed)."
    )

    output_path = _resolve_export_target(
        docs_finding_dir=docs_finding_dir,
        selected_module=selected_module,
        safe_version=safe_version,
    )
    print(f"Writing export to {output_path}...")
    write_markdown(
        output_path,
        sorted(files_to_export),
        workspace_root,
        selected_module,
        safe_version,
        lint_output,
        workspace_docs,
    )
    print(f"\nSuccess! Consolidated markdown file created: {output_path}")


def _collect_export_set(
    modules_dir: Path, module_path: Path, selected_module: str
) -> set[Path]:
    """Assemble module files plus transitively resolved shared dependencies."""
    shared_src_dir = modules_dir / "shared" / "src"
    module_to_files, symbol_to_files = index_shared_module(shared_src_dir)

    files_to_export = collect_module_files(module_path)
    add_shared_feature_dir(files_to_export, shared_src_dir, selected_module)
    resolve_and_add_shared_imports(files_to_export, module_to_files, symbol_to_files)
    return files_to_export


def _repeat_requested() -> bool:
    """Ask whether another export round should start."""
    try:
        again = input("\nExport another module? (y/n): ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\nExiting.")
        return False
    return again == "y"


def main() -> None:
    """Interactively export selected feature modules until the user stops."""
    while True:
        _export_once()
        if not _repeat_requested():
            break
    print("Done.")


if __name__ == "__main__":
    main()

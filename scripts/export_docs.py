#!/usr/bin/env python3
"""Export every workspace Markdown document into a single consolidated file.

Unlike `export_feature.py`, no source code is embedded: the export collects all
`*.md` files reachable from the workspace root, excluding anything under `.agents/`
and generated or vendor directories.
"""

import os
import re
import sys
from pathlib import Path

PYPROJECT_TOML = "pyproject.toml"
VERSION_PATTERN = re.compile(
    r'(?m)^\[project\].*?^version\s*=\s*"([^"]+)"', re.MULTILINE | re.DOTALL
)

# Sanitize version strings to a safe filename fragment (CWE-22 mitigation).
SAFE_VERSION_CHARS = re.compile(r"[^0-9A-Za-z.\-]")

# Directories pruned while walking: `.agents` and `.github` are excluded by request;
# the rest are VCS internals, caches, vendor trees, and previous exports.
EXCLUDED_DIR_NAMES = {
    ".agents",
    ".git",
    ".github",
    ".mypy_cache",
    ".pytest_cache",
    ".qwen",
    ".qwen-web",
    ".ruff_cache",
    ".venv",
    ".worktrees",
    "__pycache__",
    "build",
    "dist",
    "node_modules",
    "venv",
}


def resolve_workspace() -> tuple[Path, Path]:
    """Return (workspace_root, docs_finding_dir). Exit on missing pyproject.toml."""
    workspace_root = Path(__file__).resolve().parent.parent
    docs_finding_dir = workspace_root / ".agents" / "finding"

    if not (workspace_root / PYPROJECT_TOML).exists():
        print(
            f"Error: workspace root has no {PYPROJECT_TOML} at {workspace_root}",
            file=sys.stderr,
        )
        sys.exit(1)
    return workspace_root, docs_finding_dir


def read_workspace_version(workspace_root: Path, fallback: str = "0.1.0") -> str:
    """Return the version declared in the workspace root [project] table."""
    pyproject_toml_path = workspace_root / PYPROJECT_TOML
    try:
        content = pyproject_toml_path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        print(
            f"Warning: Could not read {pyproject_toml_path} ({e}). "
            f"Defaulting to {fallback}."
        )
        return fallback

    match = VERSION_PATTERN.search(content)
    return match.group(1) if match else fallback


def sanitize_version(version: str) -> str:
    """CWE-22: strip any character that could escape the .agents/finding directory."""
    safe = SAFE_VERSION_CHARS.sub("_", version)
    return safe or "0.0.0"


def collect_markdown_files(workspace_root: Path) -> list[Path]:
    """Return every workspace `*.md` file, sorted, pruning excluded directories."""
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(workspace_root):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIR_NAMES)
        for name in filenames:
            if name.endswith(".md"):
                found.append(Path(dirpath) / name)
    return sorted(found)


def _read_text_safe(path: Path) -> str | None:
    """Read file text, warning instead of raising on OS errors."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        print(f"Warning: Failed to read file {path} ({e})")
        return None


def _fence_for(content: str) -> str:
    """Return a backtick fence long enough to wrap the content's own fences."""
    longest = max((len(run) for run in re.findall(r"`+", content)), default=0)
    return "`" * max(3, longest + 1)


def _write_header(out, workspace_root: Path, safe_version: str, count: int) -> None:
    """Write the document title and introduction."""
    out.write(f"# Workspace Documentation (v{safe_version})\n\n")
    out.write(
        f"This document contains all {count} Markdown files of "
        f"`{workspace_root.name}`, excluding the `.agents/` and `.github/` trees."
        "\n\n---\n\n"
    )


def _write_file_list(out, workspace_root: Path, files: list[Path]) -> None:
    """Write the linked table of exported documents."""
    out.write("## File List\n\n")
    for f in files:
        rel = f.relative_to(workspace_root)
        out.write(f"- [{rel}]({f.as_uri()})\n")
    out.write("\n---\n\n")


def _write_file_bodies(out, workspace_root: Path, files: list[Path]) -> None:
    """Write every exported document inside a fenced Markdown block."""
    for f in files:
        rel = f.relative_to(workspace_root)
        out.write(f"## File: {rel}\n\n")
        content = _read_text_safe(f)
        if content is None:
            out.write("/* Error reading file */\n\n---\n\n")
            continue
        fence = _fence_for(content)
        out.write(f"{fence}markdown\n")
        out.write(content)
        if not content.endswith("\n"):
            out.write("\n")
        out.write(f"{fence}\n\n---\n\n")


def write_markdown(
    output_path: Path,
    files: list[Path],
    workspace_root: Path,
    safe_version: str,
) -> None:
    """Render the consolidated Markdown export for the whole workspace."""
    with open(output_path, "w", encoding="utf-8") as out:
        _write_header(out, workspace_root, safe_version, len(files))
        _write_file_list(out, workspace_root, files)
        _write_file_bodies(out, workspace_root, files)


def _resolve_export_target(docs_finding_dir: Path, safe_version: str) -> Path:
    """Prepare the finding directory and return the export file path."""
    docs_finding_dir.mkdir(parents=True, exist_ok=True)
    return docs_finding_dir / f"workspace_docs_v{safe_version}.md"


def main() -> None:
    """Collect every workspace document and write one consolidated Markdown export."""
    print("\n=== Lint Arwaky Docs Exporter ===")
    workspace_root, docs_finding_dir = resolve_workspace()

    files_to_export = collect_markdown_files(workspace_root)
    if not files_to_export:
        print("Error: No Markdown files found in the workspace.", file=sys.stderr)
        sys.exit(1)
    print(f"Collected {len(files_to_export)} Markdown file(s).")

    version = read_workspace_version(workspace_root)
    safe_version = sanitize_version(version)
    print(f"Version resolved: {version} (filename-safe: {safe_version})")

    output_path = _resolve_export_target(docs_finding_dir, safe_version)
    print(f"Writing export to {output_path}...")
    write_markdown(output_path, files_to_export, workspace_root, safe_version)
    print(f"\nSuccess! Consolidated markdown file created: {output_path}")


if __name__ == "__main__":
    main()

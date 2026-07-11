#!/usr/bin/env python3
"""Issue #20: Convert contract files from Protocol to ABC."""

import re
import sys
from pathlib import Path

SHARED_SRC = Path("modules/shared/src")


def convert_file(filepath: Path) -> bool:
    """Convert a single contract file. Returns True if modified."""
    content = filepath.read_text()
    original = content

    # Skip files that already use ABC
    if "from abc import" in content and "ABC" in content:
        return False

    # Skip non-protocol files (dataclasses, etc.)
    if "Protocol" not in content:
        return False

    # Step 1: Replace typing imports
    # Remove Protocol, runtime_checkable from typing import
    content = re.sub(
        r"from typing import (?:.*, )?Protocol(?:, .*)?",
        lambda m: _fix_typing_import(m.group(0)),
        content,
    )

    # Handle multi-line typing imports
    content = re.sub(
        r"from typing import \((.*?)\)",
        lambda m: _fix_multiline_typing_import(m.group(1)),
        content,
        flags=re.DOTALL,
    )

    # Add abc import if not present
    if "from abc import" not in content:
        content = "from abc import ABC, abstractmethod\n" + content

    # Step 2: Remove @runtime_checkable decorators
    content = re.sub(r"\n@runtime_checkable\n", "\n", content)

    # Step 3: Replace Protocol with ABC in class definitions
    content = re.sub(r"class (\w+)\(Protocol\)", r"class \1(ABC)", content)

    # Step 4: Add @abstractmethod to public methods without it
    content = _add_abstractmethod(content)

    if content != original:
        filepath.write_text(content)
        return True
    return False


def _fix_typing_import(import_line: str) -> str:
    """Fix a single-line typing import to remove Protocol/runtime_checkable."""
    # Parse the import
    match = re.match(r"from typing import (.+)", import_line)
    if not match:
        return import_line

    items = [x.strip() for x in match.group(1).split(",")]
    # Remove Protocol and runtime_checkable
    items = [x for x in items if x not in ("Protocol", "runtime_checkable", "runtime_checkable")]

    if not items:
        return ""  # Empty import, remove entirely

    return f"from typing import {', '.join(items)}"


def _fix_multiline_typing_import(items_str: str) -> str:
    """Fix a multi-line typing import to remove Protocol/runtime_checkable."""
    items = [x.strip().rstrip(",") for x in items_str.split("\n") if x.strip()]
    items = [x for x in items if x not in ("Protocol", "runtime_checkable")]

    if not items:
        return ""

    joined = ",\n    ".join(items)
    return f"from typing import (\n    {joined},\n)"


def _add_abstractmethod(content: str) -> str:
    """Add @abstractmethod to public methods that don't have it."""
    lines = content.split("\n")
    result = []
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Detect method definition (public, not __init__, not already has @abstractmethod)
        method_match = re.match(r"^(    )def ([a-z_]\w*)\(self.*\)(.*)?:", stripped)

        if method_match:
            indent = line[: len(line) - len(line.lstrip())]
            method_name = method_match.group(2)

            # Skip private methods and __init__
            if method_name.startswith("_"):
                result.append(line)
                i += 1
                continue

            # Check if previous non-empty line is @abstractmethod
            prev_idx = len(result) - 1
            while prev_idx >= 0 and not result[prev_idx].strip():
                prev_idx -= 1

            has_abstractmethod = (
                prev_idx >= 0 and "@abstractmethod" in result[prev_idx]
            )

            if not has_abstractmethod:
                result.append(f"{indent}@abstractmethod")

        result.append(line)
        i += 1

    return "\n".join(result)


def main():
    changed = []
    skipped = []

    for filepath in sorted(SHARED_SRC.rglob("contract_*.py")):
        if convert_file(filepath):
            changed.append(filepath)
            print(f"  CONVERTED: {filepath}")
        else:
            skipped.append(filepath)

    print(f"\nConverted: {len(changed)} files")
    print(f"Skipped: {len(skipped)} files")


if __name__ == "__main__":
    main()

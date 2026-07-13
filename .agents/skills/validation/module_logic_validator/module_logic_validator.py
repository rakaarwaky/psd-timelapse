#!/usr/bin/env python3
"""
module_logic_validator.py - AES Module Logic Compliance Validator
Location: .agents/skills/validation/module_logic_validator/

PURPOSE: Final verification for AES layer compliance.
WHEN: Run AFTER modifying agent_*, capabilities_*, or infrastructure_* files.

USAGE:
    python .agents/skills/validation/module_logic_validator/module_logic_validator.py modules/animator/
    python .agents/skills/validation/module_logic_validator/module_logic_validator.py modules/animator/src/capabilities_brush_animator.py
"""

import ast
import os
import re
import sys
from pathlib import Path
from typing import List, Dict, Tuple

# Forbidden I/O modules for Agent & Capabilities
IO_MODULES = {
    "os",
    "sys",
    "subprocess",
    "shutil",
    "pathlib",
    "socket",
    "sqlite3",
    "asyncpg",
    "sqlalchemy",
    "requests",
    "httpx",
    "aiohttp",
    "urllib",
    "glob",
    "pickle",
    "shelve",
}

IO_FUNCTIONS = {
    "open",
    "Path",
    "exists",
    "listdir",
    "remove",
    "makedirs",
    "mkdir",
    "unlink",
    "system",
    "popen",
    "run",
    "call",
    "check_output",
}


class AESComplianceVisitor(ast.NodeVisitor):
    def __init__(self, layer: str):
        self.layer = layer
        self.violations = []

    def _resolve_name(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            val_name = self._resolve_name(node.value)
            return f"{val_name}.{node.attr}" if val_name else node.attr
        return ""

    def visit_ImportFrom(self, node):
        if not node.module:
            self.generic_visit(node)
            return

        # Check forbidden layer imports
        if self.layer in ["agent", "capabilities"]:
            if "infrastructure_" in node.module:
                self.violations.append(
                    f"Line {node.lineno}: AES201 - Forbidden import (infrastructure)"
                )
        if self.layer == "capabilities":
            if "agent_" in node.module:
                self.violations.append(
                    f"Line {node.lineno}: AES201 - Forbidden import (agent)"
                )
        if self.layer == "agent":
            if "capabilities_" in node.module:
                self.violations.append(
                    f"Line {node.lineno}: AES201 - Forbidden import (capabilities)"
                )
        if self.layer == "infrastructure":
            if "capabilities_" in node.module:
                self.violations.append(
                    f"Line {node.lineno}: AES201 - Forbidden import (capabilities)"
                )
            if "agent_" in node.module:
                self.violations.append(
                    f"Line {node.lineno}: AES201 - Forbidden import (agent)"
                )

        # Check for forbidden I/O module imports
        if self.layer in ["agent", "capabilities"]:
            base_module = node.module.split(".")[0]
            if base_module in IO_MODULES:
                self.violations.append(
                    f"Line {node.lineno}: AES503 - Forbidden I/O module import: '{node.module}'"
                )

        self.generic_visit(node)

    def visit_Import(self, node):
        for name in node.names:
            if self.layer in ["agent", "capabilities"]:
                if "infrastructure_" in name.name:
                    self.violations.append(
                        f"Line {node.lineno}: AES201 - Forbidden import (infrastructure)"
                    )
            if self.layer == "capabilities":
                if "agent_" in name.name:
                    self.violations.append(
                        f"Line {node.lineno}: AES201 - Forbidden import (agent)"
                    )
            if self.layer == "agent":
                if "capabilities_" in name.name:
                    self.violations.append(
                        f"Line {node.lineno}: AES201 - Forbidden import (capabilities)"
                    )
            if self.layer == "infrastructure":
                if "capabilities_" in name.name:
                    self.violations.append(
                        f"Line {node.lineno}: AES201 - Forbidden import (capabilities)"
                    )
                if "agent_" in name.name:
                    self.violations.append(
                        f"Line {node.lineno}: AES201 - Forbidden import (agent)"
                    )

            if self.layer in ["agent", "capabilities"]:
                base_module = name.name.split(".")[0]
                if base_module in IO_MODULES:
                    self.violations.append(
                        f"Line {node.lineno}: AES503 - Forbidden I/O module import: '{name.name}'"
                    )

        self.generic_visit(node)

    def visit_BinOp(self, node):
        if self.layer == "agent":
            self.violations.append(
                f"Line {node.lineno}: AES501 - Computation (Binary Operation: {type(node.op).__name__})"
            )
        self.generic_visit(node)

    def visit_Call(self, node):
        func_name = self._resolve_name(node.func)

        # I/O checking for agent and capabilities
        if self.layer in ["agent", "capabilities"]:
            base_part = func_name.split(".")[0]
            if func_name in IO_FUNCTIONS or base_part in IO_MODULES:
                self.violations.append(
                    f"Line {node.lineno}: AES503 - I/O operation (Call: {func_name})"
                )
            elif isinstance(node.func, ast.Attribute) and node.func.attr in {
                "read",
                "write",
                "read_text",
                "write_text",
                "save",
                "load",
                "execute",
            }:
                self.violations.append(
                    f"Line {node.lineno}: AES503 - Potential I/O method call: .{node.func.attr}()"
                )

        # Computation checking for agent
        if self.layer == "agent":
            if func_name in {"sum", "len", "min", "max", "abs", "round"}:
                self.violations.append(
                    f"Line {node.lineno}: AES501 - Computation (Built-in Call: {func_name})"
                )

        self.generic_visit(node)


def check_file(filepath: str, layer: str) -> List[str]:
    violations = []

    # Regex checks for business logic keywords
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()
            for i, line in enumerate(lines, 1):
                if layer in ["agent", "infrastructure"]:
                    for pattern in [
                        r"\bif\b.*compliance",
                        r"\bif\b.*validation",
                        r"\bif\b.*business",
                        r"\bif\b.*rule",
                    ]:
                        if re.search(pattern, line, re.IGNORECASE):
                            violations.append(
                                f"Line {i}: AES502 - Business logic (Keyword)"
                            )
                            break
    except Exception as e:
        violations.append(f"Error reading file lines: {e}")

    # AST checks
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
        tree = ast.parse(source, filename=filepath)
        visitor = AESComplianceVisitor(layer)
        visitor.visit(tree)
        violations.extend(visitor.violations)
    except SyntaxError as e:
        violations.append(f"Line {e.lineno}: AST Parsing Syntax Error: {e.msg}")
    except Exception as e:
        violations.append(f"AST General Error: {e}")

    # Remove duplicates and sort by line number
    unique_violations = sorted(
        list(set(violations)),
        key=lambda x: int(x.split(":")[0].split(" ")[1]) if "Line" in x else 0,
    )
    return unique_violations


def check_protocol_compliance(module_dir: str) -> List[Tuple[str, str, int, int]]:
    """Check 1 capability class = 1 protocol file."""
    results = []
    
    # Mapping of capability file names to protocol base names
    CAPABILITY_TO_PROTOCOL = {
        "capabilities_brush_animator": "animate_brush",
        "capabilities_brush_generator": "brush_generator",
        "capabilities_camera_processor": "camera_director",
        "capabilities_drag_processor": "drag_path",
        "capabilities_position_resolver": "position_resolver",
        "capabilities_timeline_processor": "timeline_processor",
        "capabilities_animation_path_builder": "animation_path_builder",
        "capabilities_validation_checker": "validation_checker",
        "capabilities_animator_state": "animator_state",
    }
    
    # Find all protocol files first
    proto_files = {}
    for proto_file in Path(module_dir).parent.parent.glob("**/contract_*_protocol.py"):
        with open(proto_file) as f:
            source = f.read()
        tree = ast.parse(source)
        classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
        if classes:
            # Extract the base name (e.g., "animate_brush" from "contract_animate_brush_protocol.py")
            base = proto_file.stem.replace("contract_", "").replace("_protocol", "")
            proto_files[base] = {
                "path": proto_file,
                "abstract_count": sum(
                    1
                    for node in ast.walk(tree)
                    if isinstance(node, ast.FunctionDef)
                    and any(
                        isinstance(d, ast.Name) and d.id == "abstractmethod"
                        for d in node.decorator_list
                    )
                ),
                "class_count": len(classes),
            }
    
    for cap_file in sorted(Path(module_dir).glob("**/capabilities_*.py")):
        with open(cap_file) as f:
            source = f.read()

        tree = ast.parse(source)
        classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]

        if len(classes) == 0:
            results.append((cap_file.name, "NO CLASS", 0, 0))
            continue
        
        # Filter out helper classes (starting with underscore or very small)
        main_classes = [c for c in classes if not c.name.startswith('_')]
        if len(main_classes) > 1:
            results.append((cap_file.name, "MULTIPLE CLASSES", len(main_classes), 0))
            continue
        
        # Find matching protocol file
        cap_base = cap_file.stem  # e.g., "capabilities_brush_animator"
        proto_key = CAPABILITY_TO_PROTOCOL.get(cap_base)
        if not proto_key:
            # Try default mapping
            proto_key = cap_base.replace("capabilities_", "")
        
        proto_info = proto_files.get(proto_key)
        
        if not proto_info:
            results.append((cap_file.name, "NO PROTOCOL", len(main_classes), 0))
            continue
        
        # Count public methods in capability (excluding __init__)
        public_count = sum(
            1
            for node in main_classes[0].body
            if isinstance(node, ast.FunctionDef)
            and not node.name.startswith("_")
        )
        
        abstract_count = proto_info["abstract_count"]
        
        if public_count > abstract_count:
            results.append(
                (cap_file.name, "EXTRA PUBLIC METHODS", public_count, abstract_count)
            )
        else:
            results.append((cap_file.name, "OK", public_count, abstract_count))
    
    return results


def main():
    module_dir = sys.argv[1] if len(sys.argv) > 1 else "modules"

    print("=" * 60)
    print("  AES Module Logic Compliance Report")
    print("=" * 60)
    print(f"  Project: {module_dir}")
    print()

    total_violations = 0

    # Layer compliance check
    for layer in ["agent", "capabilities", "infrastructure"]:
        print(f"📁 Layer: {layer}")

        for filepath in sorted(Path(module_dir).glob(f"**/{layer}_*.py")):
            violations = check_file(str(filepath), layer)
            if violations:
                print(f"   ❌ {filepath}")
                for v in violations:
                    print(f"      {v}")
                total_violations += len(violations)
            else:
                print(f"   ✅ {filepath}")
        print()

    # Protocol compliance check
    print("📁 Protocol Compliance:")
    protocol_results = check_protocol_compliance(module_dir)
    for name, status, public, abstract in protocol_results:
        if status == "OK":
            print(f"   ✅ {name} | public={public} | abstract={abstract}")
        else:
            print(f"   ❌ {name} | {status} | public={public} | abstract={abstract}")
            if status != "OK":
                total_violations += 1
    print()

    print("=" * 60)
    print("  Summary")
    print("=" * 60)
    print(f"  Total Violations: {total_violations}")
    print("=" * 60)

    if total_violations > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()

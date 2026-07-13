#!/usr/bin/env python3
"""
check_module_logic.py - AES Module Logic Compliance Checker
Location: .agents/skills/validation/check-module-logic/
"""

import ast
import os
import re
import sys
from pathlib import Path
from typing import List

# Defined lists of forbidden I/O modules and functions for Agent & Capabilities
IO_MODULES = {
    "os", "sys", "subprocess", "shutil", "pathlib", "socket", "sqlite3",
    "asyncpg", "sqlalchemy", "requests", "httpx", "aiohttp", "urllib", "glob",
    "pickle", "shelve"
}

IO_FUNCTIONS = {
    "open", "Path", "exists", "listdir", "remove", "makedirs", "mkdir", "unlink",
    "system", "popen", "run", "call", "check_output"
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
        
        # 1. Check forbidden layers imports
        if self.layer in ['agent', 'capabilities']:
            if "infrastructure_" in node.module:
                self.violations.append(f"Line {node.lineno}: AES201 - Forbidden import (infrastructure)")
        if self.layer == 'capabilities':
            if "agent_" in node.module:
                self.violations.append(f"Line {node.lineno}: AES201 - Forbidden import (agent)")
        if self.layer == 'agent':
            if "capabilities_" in node.module:
                self.violations.append(f"Line {node.lineno}: AES201 - Forbidden import (capabilities)")
        if self.layer == 'infrastructure':
            if "capabilities_" in node.module:
                self.violations.append(f"Line {node.lineno}: AES201 - Forbidden import (capabilities)")
            if "agent_" in node.module:
                self.violations.append(f"Line {node.lineno}: AES201 - Forbidden import (agent)")

        # 2. Check for forbidden I/O module imports in agent & capabilities
        if self.layer in ['agent', 'capabilities']:
            base_module = node.module.split('.')[0]
            if base_module in IO_MODULES:
                self.violations.append(f"Line {node.lineno}: AES503 - Forbidden I/O module import: '{node.module}'")
        
        self.generic_visit(node)

    def visit_Import(self, node):
        for name in node.names:
            # 1. Check forbidden layers imports
            if self.layer in ['agent', 'capabilities']:
                if "infrastructure_" in name.name:
                    self.violations.append(f"Line {node.lineno}: AES201 - Forbidden import (infrastructure)")
            if self.layer == 'capabilities':
                if "agent_" in name.name:
                    self.violations.append(f"Line {node.lineno}: AES201 - Forbidden import (agent)")
            if self.layer == 'agent':
                if "capabilities_" in name.name:
                    self.violations.append(f"Line {node.lineno}: AES201 - Forbidden import (capabilities)")
            if self.layer == 'infrastructure':
                if "capabilities_" in name.name:
                    self.violations.append(f"Line {node.lineno}: AES201 - Forbidden import (capabilities)")
                if "agent_" in name.name:
                    self.violations.append(f"Line {node.lineno}: AES201 - Forbidden import (agent)")

            # 2. Check for forbidden I/O module imports in agent & capabilities
            if self.layer in ['agent', 'capabilities']:
                base_module = name.name.split('.')[0]
                if base_module in IO_MODULES:
                    self.violations.append(f"Line {node.lineno}: AES503 - Forbidden I/O module import: '{name.name}'")

        self.generic_visit(node)

    def visit_BinOp(self, node):
        # Arithmetic calculations forbidden in agent
        if self.layer == 'agent':
            self.violations.append(f"Line {node.lineno}: AES501 - Computation (Binary Operation: {type(node.op).__name__})")
        self.generic_visit(node)

    def visit_Call(self, node):
        func_name = self._resolve_name(node.func)
        
        # I/O checking for agent and capabilities
        if self.layer in ['agent', 'capabilities']:
            # Match directly against known functions or modules
            base_part = func_name.split('.')[0]
            if func_name in IO_FUNCTIONS or base_part in IO_MODULES:
                self.violations.append(f"Line {node.lineno}: AES503 - I/O operation (Call: {func_name})")
            # Catch method calls like path.read_text or file.write
            elif isinstance(node.func, ast.Attribute) and node.func.attr in {"read", "write", "read_text", "write_text", "save", "load", "execute"}:
                self.violations.append(f"Line {node.lineno}: AES503 - Potential I/O method call: .{node.func.attr}()")
        
        # Computation checking for agent
        if self.layer == 'agent':
            if func_name in {"sum", "len", "min", "max", "abs", "round"}:
                self.violations.append(f"Line {node.lineno}: AES501 - Computation (Built-in Call: {func_name})")

        self.generic_visit(node)


def check_file(filepath: str, layer: str) -> List[str]:
    violations = []
    
    # 1. Regex checks for lines (business logic keywords in agent & infrastructure)
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()
            for i, line in enumerate(lines, 1):
                if layer in ['agent', 'infrastructure']:
                    for pattern in [r'\bif\b.*compliance', r'\bif\b.*validation', r'\bif\b.*business', r'\bif\b.*rule']:
                        if re.search(pattern, line, re.IGNORECASE):
                            violations.append(f"Line {i}: AES502 - Business logic (Keyword)")
                            break
    except Exception as e:
        violations.append(f"Error reading file lines: {e}")

    # 2. AST checks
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
    unique_violations = sorted(list(set(violations)), key=lambda x: int(x.split(":")[0].split(" ")[1]) if "Line" in x else 0)
    return unique_violations


def main():
    module_dir = sys.argv[1] if len(sys.argv) > 1 else 'modules'
    
    print("=" * 60)
    print("  AES Module Logic Compliance Report (AST)")
    print("=" * 60)
    print(f"  Project: {module_dir}")
    print()
    
    total_violations = 0

    for layer in ['agent', 'capabilities', 'infrastructure']:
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
    
    print("=" * 60)
    print("  Summary")
    print("=" * 60)
    print(f"  Total Logic Violations: {total_violations}")
    print("=" * 60)

    if total_violations > 0:
        sys.exit(1)


if __name__ == '__main__':
    main()

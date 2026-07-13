#!/usr/bin/env python3
"""Scanner to find boilerplate facades, pass-through property readers, and forwarding functions."""

import argparse
import ast
import os
import sys
from typing import Any, List, Dict

BUILTINS = {
    "sorted", "min", "max", "len", "int", "str", "float", "list", "dict", "set",
    "tuple", "enumerate", "zip", "sum", "any", "all", "getattr", "setattr", "hasattr",
    "isinstance", "issubclass", "callable", "type"
}


def is_pass_through_attr(node: ast.AST) -> bool:
    """Detects return expressions like `return obj.attribute` or `return self.obj.attribute`."""
    if not isinstance(node, ast.Return) or node.value is None:
        return False
    val = node.value
    if isinstance(val, ast.Attribute):
        # Ignore class/enum attribute access like EasingFunction.EASE_IN_OUT
        if isinstance(val.value, ast.Name) and val.value.id and val.value.id[0].isupper():
            return False
        return True
    return False


def is_forwarding_call(node: ast.AST) -> bool:
    """Detects return expressions like `return other_func(*args)` while avoiding false positives."""
    if not isinstance(node, ast.Return) or node.value is None:
        return False
    val = node.value
    if not isinstance(val, ast.Call):
        return False

    func = val.func
    if isinstance(func, ast.Name):
        # Class constructors are NOT forwarding calls
        if func.id and func.id[0].isupper():
            return False
        # Built-in functions are NOT forwarding calls
        if func.id in BUILTINS:
            return False
    elif isinstance(func, ast.Attribute):
        # Dictionary, list, and set methods are NOT forwarding calls
        if func.attr in {"get", "keys", "values", "items", "append", "pop", "clear", "split", "strip", "lower", "upper"}:
            return False
        # Check if the attribute target is a class (constructor or enum target)
        if isinstance(func.value, ast.Name) and func.value.id and func.value.id[0].isupper():
            return False

    return True


def analyze_file(filepath: str) -> None:
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
    except Exception as e:
        print(f"Error reading file {filepath}: {e}", file=sys.stderr)
        return

    try:
        tree = ast.parse(source, filename=filepath)
    except SyntaxError as e:
        print(f"Syntax error parsing {filepath}: {e}", file=sys.stderr)
        return

    findings = []
    class_reports = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            class_name = node.name
            
            # Skip dependency injection containers (which are standard architectural boilerplate providers)
            if "Container" in class_name:
                continue

            # Skip classes implementing interface protocols or ports
            is_contract = False
            for base in node.bases:
                if isinstance(base, ast.Name) and ("Protocol" in base.id or "Port" in base.id):
                    is_contract = True
                    break
                elif isinstance(base, ast.Attribute) and ("Protocol" in base.attr or "Port" in base.attr):
                    is_contract = True
                    break
            if is_contract:
                continue

            total_methods = 0
            boilerplate_methods = []

            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    # Ignore __init__ unless it is empty/trivial
                    if item.name == "__init__":
                        continue
                    total_methods += 1
                    
                    body = item.body
                    if len(body) > 0 and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                        # Skip docstring
                        body = body[1:]
                    
                    if len(body) == 1:
                        stmt = body[0]
                        if is_pass_through_attr(stmt):
                            boilerplate_methods.append({
                                "name": item.name,
                                "type": "pass-through getter",
                                "line": item.lineno
                            })
                        elif is_forwarding_call(stmt):
                            boilerplate_methods.append({
                                "name": item.name,
                                "type": "forwarding call",
                                "line": item.lineno
                            })

            if total_methods > 0 and len(boilerplate_methods) == total_methods:
                class_reports.append({
                    "class": class_name,
                    "methods": boilerplate_methods,
                    "line": node.lineno
                })
            elif boilerplate_methods:
                for m in boilerplate_methods:
                    findings.append({
                        "context": f"Class {class_name}",
                        "method": m["name"],
                        "type": m["type"],
                        "line": m["line"]
                    })

        elif isinstance(node, ast.FunctionDef) and isinstance(getattr(node, "parent", None), ast.Module):
            # Module-level functions
            body = node.body
            if len(body) > 0 and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                body = body[1:]
            if len(body) == 1:
                stmt = body[0]
                if is_pass_through_attr(stmt):
                    findings.append({
                        "context": "Module level",
                        "method": node.name,
                        "type": "pass-through getter",
                        "line": node.lineno
                    })
                elif is_forwarding_call(stmt):
                    findings.append({
                        "context": "Module level",
                        "method": node.name,
                        "type": "forwarding call",
                        "line": node.lineno
                    })

    if not findings and not class_reports:
        return

    print("=" * 80)
    print(f"File: {filepath}")
    print("=" * 80)

    if class_reports:
        print("\n🚨 DETECTED REDUNDANT BOILERPLATE/FACADE CLASSES:")
        print("-" * 80)
        for rep in class_reports:
            print(f"Line {rep['line']}: Class '{rep['class']}' has 100% boilerplate methods:")
            for m in rep["methods"]:
                print(f"  - Line {m['line']}: {m['name']} ({m['type']})")
        print("\nRecommendation:")
        print("  This class has no unique domain logic. Eliminate this class completely.")
        print("  Callers should access attributes or call target functions directly.")

    if findings:
        print("\n⚠️ DETECTED INDIVIDUAL BOILERPLATE METHODS/FUNCTIONS:")
        print("-" * 80)
        for f in findings:
            print(f"Line {f['line']}: [{f['context']}] Function '{f['method']}' is a {f['type']}")
        print("\nRecommendation:")
        print("  Simplify by directly importing and calling the target function,")
        print("  or access attributes directly instead of using a pass-through wrapper.")
    print("=" * 80 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scan Python files for boilerplate and facade patterns.")
    parser.add_argument("paths", nargs="+", help="Files or directories to scan.")
    args = parser.parse_args()

    for path in args.paths:
        if os.path.isdir(path):
            for root, _, files in os.walk(path):
                for file in files:
                    if file.endswith(".py"):
                        analyze_file(os.path.join(root, file))
        elif os.path.isfile(path) and path.endswith(".py"):
            analyze_file(path)
        else:
            print(f"Invalid path: {path}", file=sys.stderr)


if __name__ == "__main__":
    main()

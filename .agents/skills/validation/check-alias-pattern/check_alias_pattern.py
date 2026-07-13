#!/usr/bin/env python3
"""Scanner to validate that capability class static methods are correctly aliased at the module level (Alias Pattern) to satisfy AES303."""

import argparse
import ast
import os
import sys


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

    # 1. Gather all class definitions and their static methods
    class_methods = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            class_name = node.name
            methods = []
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    # Check if it has a staticmethod decorator
                    is_static = False
                    for dec in item.decorator_list:
                        if isinstance(dec, ast.Name) and dec.id == "staticmethod":
                            is_static = True
                            break
                    if is_static and not item.name.startswith("_"):
                        methods.append(item.name)
            if methods:
                class_methods[class_name] = methods

    if not class_methods:
        return

    # 2. Gather module-level assignments of the form alias = Class.method
    aliases = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            # We look for simple targets: name = Attribute(Name(Class), method)
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                target_name = node.targets[0].id
                if isinstance(node.value, ast.Attribute) and isinstance(node.value.value, ast.Name):
                    source_class = node.value.value.id
                    source_method = node.value.attr
                    
                    if source_class in class_methods and source_method in class_methods[source_class]:
                        aliases[(source_class, source_method)] = target_name

    # 3. Analyze alias coverage
    missing_aliases = []
    found_aliases = []

    for class_name, methods in class_methods.items():
        for method in methods:
            alias_name = aliases.get((class_name, method))
            if alias_name:
                found_aliases.append((class_name, method, alias_name))
            else:
                missing_aliases.append((class_name, method))

    # Print results
    print("=" * 80)
    print(f"File: {filepath}")
    print(f"Verified {len(found_aliases)} correct aliases.")
    
    if missing_aliases:
        print(f"WARNING: Found {len(missing_aliases)} static methods missing module-level aliases (violates Capability export convention):")
        print("-" * 80)
        for class_name, method in missing_aliases:
            print(f" - {class_name}.{method} is missing alias.")
        
        print("\nArchitectural Recommendation:")
        print("----------------------------")
        print("This pattern is required to satisfy AES303 (class definition requirement) while enabling clean module imports.")
        print("Please append the following assignments at the bottom of the file:")
        print("-" * 40)
        for class_name, method in missing_aliases:
            print(f"{method} = {class_name}.{method}")
        print("-" * 40)
    else:
        print("Status: All static methods are correctly aliased! (AES303 & Import compliant)")
    print("=" * 80 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scan Python files for class-method alias pattern completeness.")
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

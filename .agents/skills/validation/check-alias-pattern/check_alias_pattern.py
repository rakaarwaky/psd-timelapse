#!/usr/bin/env python3
"""Scanner to find static-method-to-module-level alias patterns and suggest cleaner refactoring."""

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
                    if is_static:
                        methods.append(item.name)
            if methods:
                class_methods[class_name] = methods

    # 2. Gather module-level assignments of the form alias = Class.method
    aliases = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            # We look for simple targets: name = Attribute(Name(Class), method)
            if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                target_name = node.targets[0].id
                if isinstance(node.value, ast.Attribute) and isinstance(node.value.value, ast.Name):
                    source_class = node.value.value.id
                    source_method = node.value.attr
                    
                    if source_class in class_methods and source_method in class_methods[source_class]:
                        aliases.append({
                            "alias": target_name,
                            "class": source_class,
                            "method": source_method,
                            "line": node.lineno
                        })

    if not aliases:
        return

    print("=" * 80)
    print(f"File: {filepath}")
    print(f"Detected {len(aliases)} class-bound static method aliases (Alias Pattern):")
    print("-" * 80)

    for entry in aliases:
        print(f"Line {entry['line']}: {entry['alias']} = {entry['class']}.{entry['method']}")

    print("\nArchitectural Recommendation:")
    print("----------------------------")
    print("This pattern is a compromise used to export class-less capability functions.")
    print("To refactor this into clean, standard Pythonic capability design:")
    print("1. Remove the class wrapping.")
    print("2. Define the functions directly at the module level.")
    print("3. Delete the alias assignment at the bottom.")
    print("\nExample Refactoring:")
    print("-" * 40)
    
    # Generate refactored example for the first found class
    example_class = aliases[0]["class"]
    print(f"# BEFORE:")
    print(f"class {example_class}:")
    print(f"    @staticmethod")
    print(f"    def {aliases[0]['method']}(...):")
    print(f"        ...")
    print(f"\n{aliases[0]['alias']} = {example_class}.{aliases[0]['method']}")
    print(f"\n# AFTER (Cleanest architectural pattern):")
    print(f"def {aliases[0]['alias']}(...):")
    print(f"    ...")
    print("=" * 80 + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scan Python files for class-method alias pattern.")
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

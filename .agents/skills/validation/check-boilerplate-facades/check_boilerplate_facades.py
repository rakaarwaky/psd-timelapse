#!/usr/bin/env python3
"""Scanner to validate and detect meaningless features, empty stubs, and unimplemented contract protocols."""

import argparse
import ast
import os
import sys
import glob
from typing import Dict, List, Set, Tuple


def is_stub(node: ast.FunctionDef) -> bool:
    """Checks if a function body is just pass, ellipsis, or NotImplementedError."""
    body = node.body
    # Skip docstring if present
    if len(body) > 0 and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        body = body[1:]
    
    if len(body) != 1:
        return False
        
    stmt = body[0]
    
    # Check for 'pass'
    if isinstance(stmt, ast.Pass):
        return True
        
    # Check for '...' (ellipsis)
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and stmt.value.value is Ellipsis:
        return True
        
    # Check for 'raise NotImplementedError'
    if isinstance(stmt, ast.Raise):
        if isinstance(stmt.exc, ast.Call) and isinstance(stmt.exc.func, ast.Name) and stmt.exc.func.id == "NotImplementedError":
            return True
        elif isinstance(stmt.exc, ast.Name) and stmt.exc.id == "NotImplementedError":
            return True
            
    return False


def is_forwarding_call(node: ast.AST) -> bool:
    """Detects return expressions like `return other_func(*args)`."""
    if not isinstance(node, ast.Return) or node.value is None:
        return False
    val = node.value
    if not isinstance(val, ast.Call):
        return False
    return True


def scan_file(filepath: str) -> Tuple[List[Dict], List[Dict]]:
    stubs = []
    forwarders = []
    
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
    except Exception as e:
        print(f"Error reading file {filepath}: {e}", file=sys.stderr)
        return [], []

    try:
        tree = ast.parse(source, filename=filepath)
    except SyntaxError as e:
        print(f"Syntax error parsing {filepath}: {e}", file=sys.stderr)
        return [], []

    # Check if this is a contract file (in which case stubs are expected/required)
    is_contract_file = "contract_" in os.path.basename(filepath) or "shared" in filepath

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            class_name = node.name
            
            # Skip classes implementing interface protocols or ports
            is_contract = False
            for base in node.bases:
                if isinstance(base, ast.Name) and ("Protocol" in base.id or "Port" in base.id or "Aggregate" in base.id):
                    is_contract = True
                    break
                elif isinstance(base, ast.Attribute) and ("Protocol" in base.attr or "Port" in base.attr or "Aggregate" in base.attr):
                    is_contract = True
                    break
            
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    # Ignore standard constructor
                    if item.name == "__init__":
                        continue
                        
                    if is_stub(item) and not is_contract_file and not is_contract:
                        stubs.append({
                            "name": f"{class_name}.{item.name}",
                            "line": item.lineno
                        })
                    elif not is_contract_file and not is_contract and len(item.body) == 1 and is_forwarding_call(item.body[0]):
                        forwarders.append({
                            "name": f"{class_name}.{item.name}",
                            "line": item.lineno
                        })
        elif isinstance(node, ast.FunctionDef) and not is_contract_file:
            # Module level functions
            if is_stub(node):
                stubs.append({
                    "name": node.name,
                    "line": node.lineno
                })
            elif len(node.body) == 1 and is_forwarding_call(node.body[0]):
                forwarders.append({
                    "name": node.name,
                    "line": node.lineno
                })
                
    return stubs, forwarders


def scan_unimplemented_contracts(root_path: str) -> List[Dict]:
    unimplemented = []
    
    # 1. Find all contract classes in modules/shared/src/
    contract_classes = {}
    shared_path = os.path.join(root_path, "shared/src/")
    if not os.path.exists(shared_path):
        # Fallback to general modules folder
        shared_path = os.path.join(root_path, "modules/shared/src/")
    
    contract_files = glob.glob(os.path.join(shared_path, "**/contract_*.py"), recursive=True)
    if not contract_files:
        # Retry with current directory search
        contract_files = glob.glob("**/contract_*.py", recursive=True)

    for filepath in contract_files:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=filepath)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    class_name = node.name
                    contract_classes[class_name] = filepath
        except Exception:
            pass

    # 2. Find all concrete classes and their base classes in sibling src folders
    concrete_bases = set()
    src_files = glob.glob(os.path.join(root_path, "**/src/*.py"), recursive=True)
    if not src_files:
        src_files = glob.glob("**/*.py", recursive=True)

    for filepath in src_files:
        # Ignore shared folder itself
        if "shared" in filepath:
            continue
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=filepath)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    for base in node.bases:
                        if isinstance(base, ast.Name):
                            concrete_bases.add(base.id)
                        elif isinstance(base, ast.Attribute):
                            concrete_bases.add(base.attr)
        except Exception:
            pass

    # 3. Report any contract classes that are not implemented anywhere
    for contract, filepath in contract_classes.items():
        # Check standard implementations and imports
        # Account for standard import aliasing (e.g. _port_animator_manifest_writer)
        aliased_match = False
        for base in concrete_bases:
            if base == contract or base == f"_port_{contract.lower()}" or base.lower() in contract.lower():
                aliased_match = True
                break
        
        if not aliased_match:
            unimplemented.append({
                "contract": contract,
                "file": filepath
            })
            
    return unimplemented


def main() -> None:
    parser = argparse.ArgumentParser(description="Scan for stubs, unimplemented contract layers, and meaningless boilerplate.")
    parser.add_argument("paths", nargs="+", help="Files or directories to scan.")
    args = parser.parse_args()

    all_stubs = []
    all_forwarders = []
    
    for path in args.paths:
        if os.path.isdir(path):
            for root, _, files in os.walk(path):
                for file in files:
                    if file.endswith(".py"):
                        f_stubs, f_forwards = scan_file(os.path.join(root, file))
                        if f_stubs:
                            all_stubs.append((os.path.join(root, file), f_stubs))
                        if f_forwards:
                            all_forwarders.append((os.path.join(root, file), f_forwards))
        elif os.path.isfile(path) and path.endswith(".py"):
            f_stubs, f_forwards = scan_file(path)
            if f_stubs:
                all_stubs.append((path, f_stubs))
            if f_forwards:
                all_forwarders.append((path, f_forwards))

    # Perform unimplemented contracts check if directories are scanned
    unimplemented_contracts = []
    for path in args.paths:
        if os.path.isdir(path):
            unimplemented_contracts.extend(scan_unimplemented_contracts(path))

    # Print Report
    print("=" * 80)
    print("      ADVANCED MEANINGLESS FEATURE & BOILERPLATE DETECTOR REPORT")
    print("=" * 80)

    if unimplemented_contracts:
        print("\n🚨 UNIMPLEMENTED CONTRACT CLASSES (MEANINGLESS ABSTRACTIONS):")
        print("-" * 80)
        for entry in unimplemented_contracts:
            # Simplify path for readability
            rel_path = os.path.relpath(entry["file"])
            print(f" - Protocol '{entry['contract']}' in {rel_path} has NO concrete subclass.")
        print("\nRecommendation:")
        print("  These abstract boundaries are defined but unused in the codebase.")
        print("  If they are not part of the active MVP scope, delete these files to reduce complexity.")
        print("-" * 80)

    if all_stubs:
        print("\n🚨 EMPTY STUBS / PLACEHOLDER FUNCTIONS:")
        print("-" * 80)
        for filepath, stubs in all_stubs:
            rel_path = os.path.relpath(filepath)
            print(f"File: {rel_path}")
            for stub in stubs:
                print(f"  - Line {stub['line']}: {stub['name']} (empty/pass/ellipsis)")
        print("\nRecommendation:")
        print("  These methods/functions have no concrete logic implemented.")
        print("  If these features are not required for MVP, delete them.")
        print("-" * 80)

    if all_forwarders:
        print("\n⚠️ REDUNDANT FORWARDING METHODS (outside of protocols):")
        print("-" * 80)
        for filepath, forwards in all_forwarders:
            rel_path = os.path.relpath(filepath)
            print(f"File: {rel_path}")
            for fwd in forwards:
                print(f"  - Line {fwd['line']}: {fwd['name']} (forwarding call)")
        print("\nRecommendation:")
        print("  Simplify forwarding calls by calling the target attribute/function directly.")
        print("-" * 80)

    if not unimplemented_contracts and not all_stubs and not all_forwarders:
        print("\nStatus: Clean! No meaningless stubs or unimplemented contract layers detected.")
    print("=" * 80)


if __name__ == "__main__":
    main()

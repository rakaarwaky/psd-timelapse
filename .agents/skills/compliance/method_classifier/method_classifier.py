#!/usr/bin/env python3
"""
method_classifier.py - Method Classification Validator
Location: .agents/skills/validation/method_classifier/

PURPOSE: Final verification for Public/Helper/Utility classification.
WHEN: Run AFTER modifying capabilities_* or infrastructure_* files.

USAGE:
    python .agents/skills/validation/method_classifier/method_classifier.py modules/animator/src/capabilities_brush_animator.py
    python .agents/skills/validation/method_classifier/method_classifier.py modules/animator/
"""

import ast
import re
import sys
from pathlib import Path
from typing import List, Tuple


def extract_classification(comment: str) -> str:
    """Extract classification from comment like '# [Public] ...'."""
    match = re.search(r'\[(Public|Helper|Utility)\]', comment)
    return match.group(1) if match else ""


def check_file(filepath: str) -> List[str]:
    """Check method classification and ordering in a file."""
    violations = []
    
    try:
        with open(filepath) as f:
            source = f.read()
        tree = ast.parse(source)
    except SyntaxError as e:
        violations.append(f"SYNTAX ERROR: Line {e.lineno}: {e.msg}")
        return violations
    
    # Get all comments with line numbers
    comments = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.FunctionDef):
                    # Get the comment above this function
                    start_line = item.lineno - 1
                    lines = source.splitlines()
                    
                    classification = ""
                    # Look for classification comment above
                    for i in range(start_line - 1, max(0, start_line - 5), -1):
                        line = lines[i].strip()
                        if line.startswith('#'):
                            classification = extract_classification(line)
                            if classification:
                                break
                        elif line and not line.startswith('"""') and not line.startswith("'''"):
                            break
                    
                    # Check if method has classification
                    if not classification:
                        violations.append(f"Line {item.lineno}: NO CLASSIFICATION - {item.name}()")
                    
                    # Store for ordering check
                    comments[item.lineno] = {
                        "name": item.name,
                        "classification": classification,
                        "line": item.lineno,
                    }
    
    # Check ordering
    methods = sorted(comments.values(), key=lambda x: x["line"])
    
    last_public = -1
    last_helper = -1
    
    for method in methods:
        cls = method["classification"]
        line = method["line"]
        name = method["name"]
        
        if cls == "Public":
            if last_helper > 0:
                violations.append(f"Line {line}: ORDER VIOLATION - Public '{name}' after Helper")
            last_public = line
        elif cls == "Helper":
            if last_public < 0:
                violations.append(f"Line {line}: ORDER VIOLATION - Helper '{name}' before any Public")
            last_helper = line
        elif cls == "Utility":
            if last_public < 0:
                violations.append(f"Line {line}: ORDER VIOLATION - Utility '{name}' before any Public")
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python method_classifier.py <file_or_directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    all_violations = 0
    
    print("=" * 60)
    print("  Method Classification Report")
    print("=" * 60)
    print(f"  Target: {target}")
    print()
    
    path = Path(target)
    files = []
    
    if path.is_file():
        files = [path]
    elif path.is_dir():
        for f in sorted(path.glob("**/*.py")):
            if "capabilities_" in f.name or "infrastructure_" in f.name:
                files.append(f)
    
    for filepath in files:
        violations = check_file(str(filepath))
        
        if violations:
            print(f"❌ {filepath.name}")
            for v in violations:
                print(f"   {v}")
            all_violations += len(violations)
        else:
            print(f"✅ {filepath.name}")
    
    print()
    print("=" * 60)
    print(f"  Total Violations: {all_violations}")
    print("=" * 60)
    
    if all_violations > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()

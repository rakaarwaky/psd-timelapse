#!/usr/bin/env python3
"""
Cross-Import Validator
Checks for AES201 violations where capabilities import from capabilities
or infrastructure imports from infrastructure.
"""

import ast
import os
import sys
from pathlib import Path
from typing import List, Tuple


def find_violations(directory: str) -> List[Tuple[str, int, str]]:
    """Find cross-import violations."""
    violations = []
    
    for root, _, files in os.walk(directory):
        for file in files:
            if file.endswith('.py'):
                filepath = os.path.join(root, file)
                try:
                    with open(filepath, 'r') as f:
                        content = f.read()
                    
                    tree = ast.parse(content)
                    
                    for node in ast.walk(tree):
                        if isinstance(node, ast.ImportFrom):
                            module = node.module or ''
                            
                            # Check if file is capabilities importing from capabilities
                            if 'capabilities_' in file and 'capabilities_' in module:
                                violations.append((filepath, node.lineno, f"Capabilities importing from capabilities: {module}"))
                            
                            # Check if file is infrastructure importing from infrastructure
                            if 'infrastructure_' in file and 'infrastructure_' in module:
                                violations.append((filepath, node.lineno, f"Infrastructure importing from infrastructure: {module}"))
                                
                except Exception as e:
                    print(f"Error parsing {filepath}: {e}", file=sys.stderr)
    
    return violations


def main():
    if len(sys.argv) < 2:
        print("Usage: python fix_cross_import.py <directory>")
        sys.exit(1)
    
    directory = sys.argv[1]
    
    if not os.path.exists(directory):
        print(f"Directory not found: {directory}")
        sys.exit(1)
    
    violations = find_violations(directory)
    
    if violations:
        print(f"Found {len(violations)} cross-import violations:")
        for filepath, line, message in violations:
            print(f"  {filepath}:{line}: {message}")
        sys.exit(1)
    else:
        print("No cross-import violations found.")
        sys.exit(0)


if __name__ == "__main__":
    main()

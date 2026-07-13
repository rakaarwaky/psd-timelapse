#!/usr/bin/env python3
"""
test_suite_validator.py - Test Suite Validator
Location: .agents/skills/creation/create-module-test-suite/

PURPOSE: Verify test suite exists and is complete.
WHEN: Run AFTER creating test suite.

USAGE:
    python .agents/skills/creation/create-module-test-suite/test_suite_validator.py modules/animator/
"""

import sys
from pathlib import Path


def check_module(module_dir: str) -> dict:
    result = {
        "conftest": False,
        "contract_tests": False,
        "unit_tests": False,
        "integration_tests": False,
    }
    
    module_path = Path(module_dir)
    tests_dir = module_path / "tests"
    
    if tests_dir.exists():
        result["conftest"] = (tests_dir / "conftest.py").exists()
        
        contract_dir = tests_dir / "contract"
        if contract_dir.exists():
            result["contract_tests"] = any(contract_dir.glob("test_*.py"))
        
        unit_dir = tests_dir / "unit"
        if unit_dir.exists():
            result["unit_tests"] = any(unit_dir.glob("test_*.py"))
        
        integration_dir = tests_dir / "integration"
        if integration_dir.exists():
            result["integration_tests"] = any(integration_dir.glob("test_*.py"))
    
    return result


def main():
    if len(sys.argv) < 2:
        print("Usage: python test_suite_validator.py <module_directory>")
        sys.exit(1)
    
    target = sys.argv[1]
    
    print("=" * 60)
    print("  Test Suite Validation Report")
    print("=" * 60)
    
    result = check_module(target)
    
    total = 0
    for name, exists in result.items():
        status = "✅" if exists else "❌"
        print(f"  {status} {name}")
        if exists:
            total += 1
    
    print()
    print(f"  Score: {total}/4")
    print("=" * 60)
    
    sys.exit(0 if total == 4 else 1)


if __name__ == "__main__":
    main()

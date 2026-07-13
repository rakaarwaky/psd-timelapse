#!/bin/bash
# check_module_logic.sh - AES Module Logic Compliance Checker
# Location: .agents/skills/validation/check-module-logic/

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$SCRIPT_DIR/check_module_logic.py" "$@"

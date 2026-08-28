#!/usr/bin/env bash
# Local CI — mirrors .github/workflows/ci.yml (test, lint, security, self-lint).
# Run all checks, print a summary, exit non-zero if any check fails.

set -u

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

PYTHON_BIN="${PYTHON_BIN:-python3}"
REPORT_DIR="$(mktemp -d /tmp/ci-local.XXXXXX)"
trap 'rm -rf "$REPORT_DIR"' EXIT

RED=$'\033[0;31m'
GREEN=$'\033[0;32m'
YELLOW=$'\033[0;33m'
BOLD=$'\033[1m'
RESET=$'\033[0m'

declare -a STEP_NAMES=()
declare -a STEP_STATUS=()

run_step() {
    local name="$1" logfile="$2"
    shift 2
    STEP_NAMES+=("$name")
    printf '%s:: %s%s\n' "$BOLD" "$name" "$RESET"
    if "$@" >"$logfile" 2>&1; then
        STEP_STATUS+=(0)
        printf '%sPASS%s %s\n' "$GREEN" "$RESET" "$name"
        return 0
    fi
    STEP_STATUS+=(1)
    printf '%sFAIL%s %s\n' "$RED" "$RESET" "$name"
    printf '\n%s--- failure output (%s) ---%s\n' "$YELLOW" "$name" "$RESET"
    tail -n 40 "$logfile"
    printf '\n'
    return 1
}

step_pytest() {
    $PYTHON_BIN -m pytest modules/ -q
}

step_ruff() {
    ruff check modules/
}

step_mypy() {
    mypy --explicit-package-bases --ignore-missing-imports \
        modules/scripting/src modules/shared/src
}

bandit_zero_findings() {
    local report="$REPORT_DIR/bandit-report.json"
    set +e
    bandit -q -r modules -f json -x "*/tests/*" >"$report"
    local scan_status=$?
    set -e
    [ -s "$report" ] || { echo "missing bandit report"; return 1; }
    SCAN_STATUS="$scan_status" REPORT="$report" $PYTHON_BIN - <<'PY'
import json
import os
from pathlib import Path

findings = json.loads(Path(os.environ["REPORT"]).read_text()).get("results", [])
print(f"Bandit findings: {len(findings)}")
for finding in findings:
    print(finding["test_id"], finding["filename"], finding["line_number"], finding["issue_text"])
raise SystemExit(1 if findings or int(os.environ["SCAN_STATUS"]) != 0 else 0)
PY
}

lint_arwaky_zero_findings() {
    local report="$REPORT_DIR/lint-arwaky-report.json"
    set +e
    lint-arwaky-cli scan . --format json >"$report"
    local scan_status=$?
    set -e
    [ -s "$report" ] || { echo "missing lint-arwaky report"; return 1; }
    SCAN_STATUS="$scan_status" REPORT="$report" $PYTHON_BIN - <<'PY'
import json
import os
from pathlib import Path

results = json.loads(Path(os.environ["REPORT"]).read_text()).get("results", [])
print(f"lint-arwaky findings: {len(results)}")
for result in results:
    print(result["code"], result["file"], result["line"])
raise SystemExit(1 if results or int(os.environ["SCAN_STATUS"]) != 0 else 0)
PY
}

printf '%sPSD Timelapse local CI%s (%s)\n\n' "$BOLD" "$RESET" "$REPO_ROOT"

FAILED=0
run_step "Tests (pytest)"            "$REPORT_DIR/pytest.log"       step_pytest                || FAILED=1
run_step "Lint (ruff)"               "$REPORT_DIR/ruff.log"         step_ruff                  || FAILED=1
run_step "Lint (mypy)"               "$REPORT_DIR/mypy.log"         step_mypy                  || FAILED=1
run_step "Security (bandit)"         "$REPORT_DIR/bandit.log"       bandit_zero_findings       || FAILED=1
run_step "Self-Lint (lint-arwaky)"   "$REPORT_DIR/lint-arwaky.log"  lint_arwaky_zero_findings  || FAILED=1

printf '\n%sSummary%s\n' "$BOLD" "$RESET"
for i in "${!STEP_NAMES[@]}"; do
    if [ "${STEP_STATUS[$i]}" -eq 0 ]; then
        printf '  %sPASS%s %s\n' "$GREEN" "$RESET" "${STEP_NAMES[$i]}"
    else
        printf '  %sFAIL%s %s\n' "$RED" "$RESET" "${STEP_NAMES[$i]}"
    fi
done

if [ "$FAILED" -ne 0 ]; then
    printf '\n%sLocal CI FAILED — do not push/PR yet.%s\n' "$RED" "$RESET"
    exit 1
fi
printf '\n%sLocal CI passed — safe to push/PR.%s\n' "$GREEN" "$RESET"

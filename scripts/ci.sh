#!/usr/bin/env bash
# ci.sh — local CI for psd-timelapse (test, lint, security, self-lint) plus
# the host-side dependency cache used by the release workflow's runner.
#
# Usage:
#   bash scripts/ci.sh                 # run all checks, exit non-zero on failure
#   bash scripts/ci.sh cache-restore   # restore node_modules/.venv from host cache
#   bash scripts/ci.sh cache-save      # save node_modules/.venv to host cache
#
# The cache lives at $PSD_CI_CACHE_DIR (default ~/.cache/psd-ci/psd-timelapse),
# keyed on the SHA-256 of packages/package-lock.json + uv.lock.

set -u

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

case "${1:-}" in
  cache-restore|cache-save)
    cache_root="${PSD_CI_CACHE_DIR:-$HOME/.cache/psd-ci}"
    dir="$cache_root/psd-timelapse"
    mkdir -p "$dir"
    key="$(cat packages/package-lock.json uv.lock 2>/dev/null | sha256sum | awk '{print $1}')"
    case "$1" in
      cache-restore)
        if [ ! -f "$dir/$key" ]; then
          echo "ci-cache: no cached $key, installing fresh"
          exit 0
        fi
        echo "ci-cache: restoring $key"
        [ -f "$dir/$key.node" ] && { mkdir -p packages; tar -xzf "$dir/$key.node" -C packages/ && echo "restored packages/node_modules"; }
        [ -f "$dir/$key.venv" ] && { tar -xzf "$dir/$key.venv" -C . && echo "restored .venv"; }
        ;;
      cache-save)
        echo "ci-cache: saving $key"
        [ -d packages/node_modules ] && tar -C packages -czf "$dir/$key.node" node_modules && echo "saved packages/node_modules ($(du -h "$dir/$key.node" | awk '{print $1}'))"
        [ -d .venv ] && tar -C . --exclude='.venv/lib/python*/site-packages/_sounddevice*' -czf "$dir/$key.venv" .venv && echo "saved .venv ($(du -h "$dir/$key.venv" | awk '{print $1}'))"
        ;;
    esac
    exit 0
    ;;
esac

PYTHON_BIN="${PYTHON_BIN:-uv run python}"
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

step_cargo_fmt() {
    if ! command -v cargo >/dev/null 2>&1; then
        echo "cargo not found — skipping cargo checks (install Rust: https://rustup.rs)"
        return 0
    fi
    cargo fmt --all -- --check
}

step_cargo_clippy() {
    if ! command -v cargo >/dev/null 2>&1; then
        echo "cargo not found — skipping cargo checks (install Rust: https://rustup.rs)"
        return 0
    fi
    cargo clippy --all-targets -p psd-animator -- -D warnings
}

step_cargo_test() {
    if ! command -v cargo >/dev/null 2>&1; then
        echo "cargo not found — skipping cargo checks (install Rust: https://rustup.rs)"
        return 0
    fi
    cargo test -p psd-animator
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
# Gate on HIGH + MED severity only (mirrors .github/workflows/ci.yml:63).
# LOW findings are gate-tolerated (e.g. AES405 AGENT_ROLE_SUBSYSTEM_COUNT
# on genuine single-subsystem features).
blocking = [r for r in results if str(r.get("severity", "")).lower() in ("high", "medium", "med", "critical")]
# lint-arwaky-cli exits non-zero whenever any finding exists, including the
# tolerated LOWs; a valid JSON report with zero blocking findings passes.
print(f"lint-arwaky findings: {len(results)} total, {len(blocking)} blocking")
for result in results:
    sev = result.get("severity", "?")
    print(f"  {sev:6} {result['code']} {result['file']}:{result['line']}")
raise SystemExit(
    1 if blocking or (not results and int(os.environ["SCAN_STATUS"]) != 0) else 0
)
PY
}

printf '%sPSD Timelapse local CI%s (%s)\n\n' "$BOLD" "$RESET" "$REPO_ROOT"

FAILED=0
run_step "Tests (pytest)"            "$REPORT_DIR/pytest.log"       step_pytest                || FAILED=1
run_step "Lint (cargo fmt)"          "$REPORT_DIR/cargo-fmt.log"    step_cargo_fmt             || FAILED=1
run_step "Lint (cargo clippy)"       "$REPORT_DIR/cargo-clippy.log" step_cargo_clippy          || FAILED=1
run_step "Tests (cargo test)"        "$REPORT_DIR/cargo-test.log"   step_cargo_test            || FAILED=1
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

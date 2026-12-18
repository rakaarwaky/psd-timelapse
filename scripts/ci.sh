#!/usr/bin/env bash
# ci.sh — local CI for psd-timelapse (Rust workspace).
#
# Usage:
#   bash scripts/ci.sh                 # run all checks, exit non-zero on failure
#   bash scripts/ci.sh cache-restore   # restore cargo registry from host cache
#   bash scripts/ci.sh cache-save      # save cargo registry to host cache
#
# The cache lives at $PSD_CI_CACHE_DIR (default ~/.cache/psd-ci/psd-timelapse),
# keyed on the SHA-256 of Cargo.lock.

set -u

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

case "${1:-}" in
  cache-restore|cache-save)
    cache_root="${PSD_CI_CACHE_DIR:-$HOME/.cache/psd-ci}"
    dir="$cache_root/psd-timelapse"
    mkdir -p "$dir"
    key="$(cat Cargo.lock 2>/dev/null | sha256sum | awk '{print $1}')"
    case "$1" in
      cache-restore)
        if [ ! -f "$dir/$key.cargo" ]; then
          echo "ci-cache: no cached $key, installing fresh"
          exit 0
        fi
        echo "ci-cache: restoring $key"
        [ -f "$dir/$key.cargo" ] && { tar -C "$HOME" -xzf "$dir/$key.cargo" && echo "restored cargo registry cache"; }
        ;;
      cache-save)
        echo "ci-cache: saving $key"
        [ -d "$HOME/.cargo/registry" ] && tar -C "$HOME" -czf "$dir/$key.cargo" .cargo/registry && echo "saved cargo registry ($(du -h "$dir/$key.cargo" | awk '{print $1}'))"
        ;;
    esac
    exit 0
    ;;
esac

if ! command -v cargo >/dev/null 2>&1; then
  echo "cargo not found — install Rust (https://rustup.rs) before running local CI." >&2
  exit 1
fi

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

step_cargo_fmt() {
    cargo fmt --all -- --check
}

step_cargo_clippy() {
    cargo clippy --all-targets -- -D warnings
}

step_cargo_test() {
    cargo test --workspace
}

run_step "Lint (cargo fmt)"       "$REPORT_DIR/cargo-fmt.log"   step_cargo_fmt      || FAILED=1
run_step "Lint (cargo clippy)"    "$REPORT_DIR/cargo-clippy.log" step_cargo_clippy || FAILED=1
run_step "Tests (cargo test)"     "$REPORT_DIR/cargo-test.log"  step_cargo_test     || FAILED=1

printf '\n%sSummary%s\n' "$BOLD" "$RESET"
for i in "${!STEP_NAMES[@]}"; do
    if [ "${STEP_STATUS[$i]}" -eq 0 ]; then
        printf '  %sPASS%s %s\n' "$GREEN" "$RESET" "${STEP_NAMES[$i]}"
    else
        printf '  %sFAIL%s %s\n' "$RED" "$RESET" "${STEP_NAMES[$i]}"
    fi
done

if [ "${FAILED:-0}" -ne 0 ]; then
    printf '\n%sLocal CI FAILED — do not push/PR yet.%s\n' "$RED" "$RESET"
    exit 1
fi
printf '\n%sLocal CI passed — safe to push/PR.%s\n' "$GREEN" "$RESET"

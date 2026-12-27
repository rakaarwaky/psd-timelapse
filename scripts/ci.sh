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

# Install effectcraft-cli so the tick-pinning test runs in the gate; skip on
# a missing architecture. A failed download degrades the test (CI-visible
# skip marker), not the gate.
ensure_effectcraft_cli() {
  if command -v effectcraft-cli >/dev/null 2>&1; then
    echo "effectcraft-cli: already installed ($(effectcraft-cli info --empty 2>/dev/null | head -1))"
    return 0
  fi
  echo "effectcraft-cli not found on PATH — attempting to install for tick-pinning test"

  local arch tmpdir os=""
  case "$(uname -m)" in
    x86_64|amd64)  arch="x86_64" ;;
    aarch64|arm64) arch="aarch64" ;;
    *)
      echo "effectcraft-cli: unsupported architecture $(uname -m); tick-pinning test will skip" >&2
      return 1
      ;;
  esac
  case "$(uname -s)" in
    Linux)  os="linux" ;;
    Darwin) os="macos" ;;
    *)
      echo "effectcraft-cli: unsupported OS $(uname -s); tick-pinning test will skip" >&2
      return 1
      ;;
  esac

  tmpdir="$(mktemp -d)"
  # Pinned for reproducibility; override from the environment to test a newer
  # CLI on a fresh runner without editing this file.
  local version="${EFFECTCRAFT_CLI_VERSION:-0.27.0}"
  local asset=""
  case "$os-$arch" in
    linux-x86_64)  asset="effectcraft-${version}-linux-x86_64.tar.gz" ;;
    linux-aarch64) asset="effectcraft-${version}-linux-aarch64.tar.gz" ;;
    macos-aarch64) asset="effectcraft-cli-${version}-macos-aarch64.zip" ;;
    *)
      echo "effectcraft-cli: no release asset for $os-$arch; tick-pinning test will skip" >&2
      rm -rf "$tmpdir"
      return 1
      ;;
  esac
  echo "  downloading https://github.com/storytold/effectcraft/releases/download/v${version}/${asset}"
  local url="https://github.com/storytold/effectcraft/releases/download/v${version}/${asset}"
  if [ "$os-$arch" = "macos-aarch64" ]; then
    # macOS aarch64 ships a .zip; everything else is a .tar.gz.
    if curl -fsSL --retry 3 -o "${tmpdir}/ec.zip" "$url"; then
      if command -v unzip >/dev/null 2>&1; then
        unzip -q "${tmpdir}/ec.zip" -d "$tmpdir"
      else
        echo "effectcraft-cli: unzip not available — cannot install macOS aarch64 asset" >&2
        rm -rf "$tmpdir"
        return 1
      fi
    else
      echo "effectcraft-cli: curl failed for $os-$arch (exit $?), asset: $url" >&2
      rm -rf "$tmpdir"
      return 1
    fi
  else
    curl -fsSL --retry 3 -o "${tmpdir}/ec.tar.gz" "$url"
    local rc=$?
    if [ $rc -ne 0 ]; then
      echo "effectcraft-cli: download failed (curl exit $rc) from $url" >&2
      rm -rf "$tmpdir"
      return 1
    fi
    tar -C "$tmpdir" -xzf ec.tar.gz
  fi
  local cli
  cli="$(find "$tmpdir" -name 'effectcraft-cli' -type f | head -1)"
  if [ -n "$cli" ]; then
    # Install to ~/.local/bin if writable, else /usr/local/bin via sudo.
    # -n keeps sudo non-interactive: an unavailable password prompt fails
    # fast instead of hanging a self-hosted runner.
    local dest="${HOME}/.local/bin/effectcraft-cli"
    mkdir -p "${HOME}/.local/bin"
    install -m 755 "$cli" "$dest" 2>/dev/null \
      || { sudo -n install -m 755 "$cli" /usr/local/bin/effectcraft-cli || { echo "effectcraft-cli: install failed (no writable dest and sudo unavailable)" >&2; rm -rf "$tmpdir"; return 1; }; dest="/usr/local/bin/effectcraft-cli"; }
    [ -x "$dest" ] || { echo "effectcraft-cli: install reported success but $dest is not executable" >&2; rm -rf "$tmpdir"; return 1; }
    command -v effectcraft-cli >/dev/null 2>&1 || { echo "effectcraft-cli: installed but not on PATH" >&2; rm -rf "$tmpdir"; return 1; }
    case ":$PATH:" in
      *":${HOME}/.local/bin:"*) ;;
      *) export PATH="${HOME}/.local/bin:${PATH}" ;;
    esac
    echo "effectcraft-cli installed at ${dest} (v${version})"
    rm -rf "$tmpdir"
    return 0
  fi
  echo "effectcraft-cli: download/install failed — tick-pinning test will SKIP (CI-visible log line)" >&2
  rm -rf "$tmpdir"
  return 1
}

ensure_effectcraft_cli || true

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

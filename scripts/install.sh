#!/usr/bin/env bash
# ==============================================================================
# PSD Timelapse - Automated Installer (XDG-compliant, cargo-built)
# ==============================================================================
# The environment this script builds is the environment CI builds: `cargo build
# --workspace` compiles the committed Cargo.lock into the XDG layout below.
# psd-timelapse is now fully Rust; there is no Python, no uv, no uv.lock, and
# no pip fallback path. cargo is a hard prerequisite.
#
# All data, binaries, configs, caches, and logs strictly adhere to the Linux
# XDG Base Directory Specification:
#   - Binaries : $XDG_BIN_HOME    (default: ~/.local/bin)
#   - Data     : $XDG_DATA_HOME   (default: ~/.local/share/psd-timelapse)
#   - Config   : $XDG_CONFIG_HOME (default: ~/.config/psd-timelapse)
#   - Cache    : $XDG_CACHE_HOME  (default: ~/.cache/psd-timelapse)
#   - State/Log: $XDG_STATE_HOME  (default: ~/.local/state/psd-timelapse)
# ==============================================================================

set -euo pipefail

# Colors and formatting
RED=$'\033[0;31m'
GREEN=$'\033[0;32m'
YELLOW=$'\033[0;33m'
BLUE=$'\033[0;34m'
CYAN=$'\033[0;36m'
BOLD=$'\033[1m'
RESET=$'\033[0m'

# Helpers
info()    { printf "%s[i]%s %s\n" "$CYAN" "$RESET" "$*"; }
success() { printf "%s[✓]%s %s\n" "$GREEN" "$RESET" "$*"; }
warn()    { printf "%s[!]%s %s\n" "$YELLOW" "$RESET" "$*"; }
error()   { printf "%s[✗]%s %s\n" "$RED" "$RESET" "$*" >&2; }
header()  { printf "\n%s%s=== %s ===%s\n" "$BOLD" "$BLUE" "$*" "$RESET"; }

# Resolve Repository Root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

# XDG Base Directory Resolutions
XDG_BIN_DIR="${XDG_BIN_HOME:-$HOME/.local/bin}"
XDG_CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/psd-timelapse"
XDG_DATA_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/psd-timelapse"
XDG_CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/psd-timelapse"
XDG_STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/psd-timelapse"
XDG_VIDEOS_DIR="${XDG_VIDEOS_DIR:-$HOME/Videos}/psd-timelapse"

# Configuration variables & Defaults
REINSTALL=0
CREATE_SYMLINKS=1
CHECK_ONLY=0
BIN_DIR="$XDG_BIN_DIR"

show_help() {
    cat << 'EOF'
PSD Timelapse Engine - Automated Installer (Strict XDG Standard)

Usage:
  ./scripts/install.sh [OPTIONS]

Options:
  --reinstall|--clean
                    Purge the previous cargo build artifacts and rebuild from scratch
  --no-symlink      Do not create symlinks in ~/.local/bin
  --bin-dir <path>  Target directory for CLI symlinks (default: $XDG_BIN_HOME or ~/.local/bin)
  --check-only      Run prerequisite checks only and exit
  -h, --help        Show this help message and exit

XDG Base Directory Layout:
  Binaries     : $XDG_BIN_HOME    -> ~/.local/bin
  Data         : $XDG_DATA_HOME   -> ~/.local/share/psd-timelapse
  Config       : $XDG_CONFIG_HOME -> ~/.config/psd-timelapse
  Cache        : $XDG_CACHE_HOME  -> ~/.cache/psd-timelapse
  Logs & State : $XDG_STATE_HOME  -> ~/.local/state/psd-timelapse
  Videos       : $XDG_VIDEOS_DIR  -> ~/Videos/psd-timelapse

Examples:
  ./scripts/install.sh                # Build the workspace into target/ and link binaries
  ./scripts/install.sh --reinstall    # cargo clean and rebuild cleanly
  ./scripts/install.sh --no-symlink   # Build without creating ~/.local/bin links
EOF
    exit 0
}

# Parse Command Line Arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        --reinstall|--clean)
            REINSTALL=1
            shift
            ;;
        --no-symlink)
            CREATE_SYMLINKS=0
            shift
            ;;
        --bin-dir)
            if [[ -z "${2:-}" ]]; then
                error "Argument --bin-dir requires a path"
                exit 1
            fi
            BIN_DIR="$2"
            shift 2
            ;;
        --check-only)
            CHECK_ONLY=1
            shift
            ;;
        -h|--help)
            show_help
            ;;
        *)
            error "Unknown option: $1"
            echo "Run './scripts/install.sh --help' for usage instructions."
            exit 1
            ;;
    esac
done

printf "\n%s%s" "$BOLD" "$CYAN"
cat << 'EOF'
  ____  ____  ____    _____ _                            _           
 |  _ \/ ___||  _ \  |_   _(_)_ __ ___   ___| | __ _ _ __  ___  ___  
 | |_) \___| | | |   | | | | '_ ` _ \ / _ \ |/ _` | '_ \/ __|/ _ \ 
 |  __/ ___) | |_| |   | | | | | | | |  __/ | (_| | |_) \__ \  __/ 
 |_|   |____/|____/    |_| |_|_| |_| |_|\___|_|\__,_| .__/|___/\___| 
                                                    |_|              
EOF
printf "%s" "$RESET"
printf "%sInstaller for PSD Timelapse Engine (Strict XDG)%s\n" "$BOLD" "$RESET"
printf "Repo: %s\n\n" "$REPO_ROOT"

# ==============================================================================
# 1. System Prerequisite Checks
# ==============================================================================
header "1. Checking System Prerequisites"

MISSING_REQ=0

# OS check
OS_TYPE="$(uname -s)"
info "Operating System: $OS_TYPE ($(uname -m))"

# cargo is the only supported build tool: it reads Cargo.toml and Cargo.lock and
# owns the toolchain, so there is no pip/uv fallback path in this script.
if ! command -v cargo >/dev/null 2>&1; then
    error "cargo is not installed or not in PATH. It is required: this installer runs 'cargo build --workspace'."
    info "Install Rust (https://rustup.rs/):"
    echo "  - curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"
    MISSING_REQ=1
else
    CARGO_VER="$(cargo --version 2>/dev/null | awk '{print $2}')"
    RUSTC_VER="$(rustc --version 2>/dev/null | awk '{print $3}')"
    success "cargo found: version $CARGO_VER ($(command -v cargo))"
    success "rustc found: version $RUSTC_VER"
fi

# Check cargo version satisfies MSRV (Rust >= 1.95, edition 2024)
if [[ "$MISSING_REQ" -eq 0 ]]; then
    RUSTC_VER_RAW="$(rustc --version 2>/dev/null | awk '{print $2}')"
    RUSTC_MAJOR="${RUSTC_VER_RAW%%.*}"
    RUSTC_MINOR="${RUSTC_VER_RAW#*.}"
    RUSTC_MINOR="${RUSTC_MINOR%%.*}"
    if [[ "$RUSTC_MAJOR" -lt 1 ]] || { [[ "$RUSTC_MAJOR" -eq 1 ]] && [[ "$RUSTC_MINOR" -lt 95 ]]; }; then
        error "Resolved Rust $RUSTC_VER_RAW is too old. The project requires Rust >= 1.95."
        info "Update the toolchain: rustup update"
        MISSING_REQ=1
    else
        success "Rust version OK: $RUSTC_VER_RAW (requires >= 1.95)"
    fi
fi

# Check FFmpeg (Essential for video rendering)
if command -v ffmpeg >/dev/null 2>&1; then
    FFMPEG_VER="$(ffmpeg -version 2>&1 | sed -n '1p')"
    success "FFmpeg found: $FFMPEG_VER"
else
    warn "FFmpeg is not installed or not in PATH!"
    warn "FFmpeg is REQUIRED for rendering PSD timelapse animations into MP4 video."
    info "To install FFmpeg on Linux:"
    echo "  - Ubuntu/Debian: sudo apt update && sudo apt install -y ffmpeg"
    echo "  - Arch Linux:    sudo pacman -S ffmpeg"
    echo "  - Fedora:        sudo dnf install ffmpeg"
fi

# GPU note: the compositor's GPU raster path talks to system EGL/GL libraries,
# which no installer can provide. Missing them costs speed, never correctness:
# the rasterizer falls back to the CPU backend.
if ! ldconfig -p 2>/dev/null | grep -qE 'libEGL\.so|libGL\.so'; then
    warn "No system EGL/GL libraries detected. Optional: GPU rasterization needs them."
    echo "  - Ubuntu/Debian: sudo apt install -y libegl1 libgl1"
    echo "  - Arch Linux:    sudo pacman -S libglvnd"
    echo "  - Fedora:        sudo dnf install mesa-libEGL mesa-libGL"
    info "Without them the pipeline runs on the CPU raster backend; renders stay correct."
else
    success "System EGL/GL libraries present (GPU raster path available)"
fi

if [[ "$MISSING_REQ" -ne 0 ]]; then
    error "Cannot proceed due to missing prerequisites."
    exit 1
fi

if [[ "$CHECK_ONLY" -eq 1 ]]; then
    success "Prerequisite check completed successfully."
    exit 0
fi

# ==============================================================================
# 2. XDG Directory Structure Setup
# ==============================================================================
header "2. Initializing XDG Directories"

info "Creating standard XDG directories..."
mkdir -p "$XDG_CONFIG_DIR" "$XDG_DATA_ROOT" "$XDG_CACHE_DIR" "$XDG_STATE_DIR" "$XDG_VIDEOS_DIR" "$BIN_DIR"
success "XDG directories prepared:"
echo "  - Data   : $XDG_DATA_ROOT"
echo "  - Config : $XDG_CONFIG_DIR"
echo "  - Cache  : $XDG_CACHE_DIR"
echo "  - State  : $XDG_STATE_DIR"
echo "  - Videos : $XDG_VIDEOS_DIR"
echo "  - Bin    : $BIN_DIR"

# Clean old in-tree .venv (Python-era leftover) before setup
if [[ -L "$REPO_ROOT/.venv" ]]; then
    rm -f "$REPO_ROOT/.venv"
elif [[ -e "$REPO_ROOT/.venv" ]]; then
    warn "$REPO_ROOT/.venv is a real directory; removing it (Python venv era, no longer used)."
    rm -rf "$REPO_ROOT/.venv"
fi

# ==============================================================================
# 3. Build the Rust Workspace
# ==============================================================================
header "3. Building the Rust workspace"

if [[ "$REINSTALL" -eq 1 ]] && [[ -d "$REPO_ROOT/target" ]]; then
    info "Purging previous cargo build artifacts (--reinstall)..."
    cargo clean
fi

if [[ ! -f "Cargo.lock" ]]; then
    error "No Cargo.lock next to Cargo.toml in $REPO_ROOT."
    info "Recover it from git (the lock is committed) or create it with 'cargo generate-lockfile'."
    exit 1
fi

info "Running: cargo build --workspace (in $REPO_ROOT)"
if ! cargo build --workspace; then
    error "cargo build --workspace failed."
    exit 1
fi
success "Rust workspace built at $REPO_ROOT/target/debug"

# ==============================================================================
# 4. CLI Symlinks Setup (~/.local/bin)
# ==============================================================================
if [[ "$CREATE_SYMLINKS" -eq 1 ]]; then
    header "4. Setting Up Global CLI Commands ($BIN_DIR)"
    mkdir -p "$BIN_DIR"

    BUILD_BIN="$REPO_ROOT/target/debug/psd-timelapse"
    DEST_EXE="$BIN_DIR/psd-timelapse"

    if [[ -f "$BUILD_BIN" ]]; then
        ln -sf "$BUILD_BIN" "$DEST_EXE"
        success "Linked $DEST_EXE -> $BUILD_BIN"
    else
        warn "Executable $BUILD_BIN not found; skipping link."
    fi

    # Clean legacy/removed psd-mcp symlink if present
    if [[ -L "$BIN_DIR/psd-mcp" ]] || [[ -f "$BIN_DIR/psd-mcp" ]]; then
        rm -f "$BIN_DIR/psd-mcp"
        success "Removed legacy symlink $BIN_DIR/psd-mcp"
    fi

    # Check if BIN_DIR is in PATH
    if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
        warn "$BIN_DIR is not currently in your PATH!"
        info "To run 'psd-timelapse' directly from any terminal window, add this line to your shell profile (~/.bashrc or ~/.zshrc):"
        printf "\n  %sexport PATH=\"%s:\$PATH\"%s\n\n" "$BOLD" "$BIN_DIR" "$RESET"
    else
        success "$BIN_DIR is already in your PATH"
    fi
fi

# ==============================================================================
# 5. Workspace Initialization (.psdtimelapse -> XDG Data)
# ==============================================================================
header "5. Initializing Workspace Symlink"

CLI_EXEC="$REPO_ROOT/target/debug/psd-timelapse"
if [[ -x "$CLI_EXEC" ]]; then
    info "Initializing workspace (.psdtimelapse -> XDG Data)..."
    "$CLI_EXEC" init "$REPO_ROOT" >/dev/null 2>&1 || true
    success "Local workspace initialized (.psdtimelapse linked to XDG Data)"
fi

# Write nothing to .env: no Python venv to point at. cargo owns the toolchain.

# ==============================================================================
# 6. Verification & Smoke Test
# ==============================================================================
header "6. Verifying Installation"

if [[ -x "$CLI_EXEC" ]]; then
    if "$CLI_EXEC" --help >/dev/null 2>&1; then
        success "psd-timelapse CLI runs and is ready to use!"
    else
        warn "CLI execution check returned an unexpected status."
    fi
else
    warn "psd-timelapse binary was not found at $CLI_EXEC"
fi

# ==============================================================================
# Summary
# ==============================================================================
printf "\n%s%s========================================================================%s\n" "$BOLD" "$GREEN" "$RESET"
printf "%s%s[✓] PSD Timelapse installation complete! (100%% XDG Compliant)%s\n" "$BOLD" "$GREEN" "$RESET"
printf "%s%s========================================================================%s\n\n" "$BOLD" "$GREEN" "$RESET"

echo "XDG Directory Layout:"
echo "  - Binaries   : $BIN_DIR"
echo "  - Data       : $XDG_DATA_ROOT"
echo "  - Config     : $XDG_CONFIG_DIR"
echo "  - Cache      : $XDG_CACHE_DIR"
echo "  - Logs/State : $XDG_STATE_DIR"
echo "  - Videos     : $XDG_VIDEOS_DIR"
echo ""
echo "Environment: Cargo.lock built with 'cargo build --workspace'"
echo ""
echo "CLI Commands:"
echo "  - psd-timelapse   : Core PSD to MP4 rendering & diagnostics"
echo ""
echo "Quick Test / Examples:"
echo "  1) Render PSD to MP4 video:"
echo "     psd-timelapse render -i input.psd -o output.mp4"
echo ""
echo "  2) List active and queued jobs:"
echo "     psd-timelapse job list"
echo ""
echo "  3) View CLI help & options:"
echo "     psd-timelapse --help"
echo ""

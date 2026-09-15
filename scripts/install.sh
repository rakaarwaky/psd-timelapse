#!/usr/bin/env bash
# ==============================================================================
# PSD Timelapse - Automated Installer (XDG-compliant, uv-locked)
# ==============================================================================
# The environment this script builds is the environment CI builds: `uv sync
# --locked` resolves the committed uv.lock into the XDG venv below. There is no
# requirements.txt and no pip fallback path; uv is a hard prerequisite.
#
# All data, virtual environments, binaries, configs, caches, and logs strictly
# adhere to the Linux XDG Base Directory Specification:
#   - Binaries : $XDG_BIN_HOME    (default: ~/.local/bin)
#   - Data/Venv: $XDG_DATA_HOME   (default: ~/.local/share/psd-timelapse/venv)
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
XDG_VENV_DIR="$XDG_DATA_ROOT/venv"
XDG_CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/psd-timelapse"
XDG_STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/psd-timelapse"
XDG_VIDEOS_DIR="${XDG_VIDEOS_DIR:-$HOME/Videos}/psd-timelapse"

# Exported before any uv call so every command in this script targets the XDG
# venv, the same variable AGENTS.md sets for a source checkout. `uv python find`
# may still print the path through an in-tree `.venv` symlink: that link points
# here, so it is the same interpreter.
export UV_PROJECT_ENVIRONMENT="$XDG_VENV_DIR"

# Configuration variables & Defaults
DEV_MODE=0
NO_EDITABLE=0
REINSTALL=0
CREATE_SYMLINKS=1
CHECK_ONLY=0
BIN_DIR="$XDG_BIN_DIR"
VENV_DIR="$XDG_VENV_DIR"
# The interpreter request handed to uv; pyproject.toml requires-python is >=3.14
# and uv downloads a managed CPython when it finds none.
PYTHON_REQUEST="3.14"

show_help() {
    cat << 'EOF'
PSD Timelapse Engine - Automated Installer (Strict XDG Standard)

Usage:
  ./scripts/install.sh [OPTIONS]

Options:
  --dev             Add the developer lint/security tools (ruff, mypy, bandit).
                    The test stack (pytest, pytest-asyncio, pytest-benchmark) is
                    already in the locked dev group and needs no flag.
  --no-editable     Install the project as a built snapshot instead of the default
                    editable checkout (uv sync installs it editable otherwise).
  --reinstall|--clean
                    Purge the XDG virtual environment and rebuild it from scratch
  --no-symlink      Do not create symlinks in ~/.local/bin
  --bin-dir <path>  Target directory for CLI symlinks (default: $XDG_BIN_HOME or ~/.local/bin)
  --python <spec>   Python the environment is built on: a version (3.14) or an
                    interpreter path, handed to uv (default: 3.14)
  --check-only      Run prerequisite checks only and exit
  -h, --help        Show this help message and exit

XDG Base Directory Layout:
  Binaries     : $XDG_BIN_HOME    -> ~/.local/bin
  Venv & Data  : $XDG_DATA_HOME   -> ~/.local/share/psd-timelapse/venv
  Config       : $XDG_CONFIG_HOME -> ~/.config/psd-timelapse
  Cache        : $XDG_CACHE_HOME  -> ~/.cache/psd-timelapse
  Logs & State : $XDG_STATE_HOME  -> ~/.local/state/psd-timelapse
  Videos       : $XDG_VIDEOS_DIR  -> ~/Videos/psd-timelapse

Examples:
  ./scripts/install.sh                # Sync the locked environment into the XDG venv
  ./scripts/install.sh --dev          # Also add ruff, mypy and bandit
  ./scripts/install.sh --no-editable  # Snapshot install: code changes need a re-run
  ./scripts/install.sh --reinstall    # Purge the venv and rebuild cleanly
EOF
    exit 0
}

# Parse Command Line Arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        --dev)
            DEV_MODE=1
            shift
            ;;
        --no-editable)
            NO_EDITABLE=1
            shift
            ;;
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
        --python)
            if [[ -z "${2:-}" ]]; then
                error "Argument --python requires a version or interpreter path"
                exit 1
            fi
            PYTHON_REQUEST="$2"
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
 | |_) \___ \| | | |   | | | | '_ ` _ \ / _ \ |/ _` | '_ \/ __|/ _ \ 
 |  __/ ___) | |_| |   | | | | | | | | |  __/ | (_| | |_) \__ \  __/ 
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

# uv is the only supported installer: it reads pyproject.toml and uv.lock and
# owns the interpreter, so there is no pip fallback path in this script.
if ! command -v uv >/dev/null 2>&1; then
    error "uv is not installed or not in PATH. It is required: this installer runs 'uv sync --locked'."
    info "Install uv (https://docs.astral.sh/uv/):"
    echo "  - curl -LsSf https://astral.sh/uv/install.sh | sh"
    echo "  - Ubuntu/Debian: sudo apt install -y uv        Fedora: sudo dnf install uv"
    echo "  - pipx install uv   (then make sure its bin dir is in PATH)"
    MISSING_REQ=1
else
    UV_VER="$(uv --version 2>/dev/null | awk '{print $2}')"
    success "uv found: version $UV_VER ($(command -v uv))"
fi

# Interpreter: uv resolves the request against pyproject requires-python (>=3.14)
if [[ "$MISSING_REQ" -eq 0 ]]; then
    if RESOLVED_PYTHON="$(uv python find "$PYTHON_REQUEST" 2>/dev/null)"; then
        PY_VER_RAW="$("$RESOLVED_PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")' 2>/dev/null || echo unknown)"
        PY_MAJOR="$("$RESOLVED_PYTHON" -c 'import sys; print(sys.version_info.major)' 2>/dev/null || echo 0)"
        PY_MINOR="$("$RESOLVED_PYTHON" -c 'import sys; print(sys.version_info.minor)' 2>/dev/null || echo 0)"
        if [[ "$PY_MAJOR" -lt 3 ]] || { [[ "$PY_MAJOR" -eq 3 ]] && [[ "$PY_MINOR" -lt 14 ]]; }; then
            error "Resolved Python $PY_VER_RAW is too old. The project requires Python >= 3.14."
            info "Re-run with --python 3.14, or let uv fetch it: uv python install 3.14"
            MISSING_REQ=1
        else
            success "Python found: $RESOLVED_PYTHON (version $PY_VER_RAW)"
        fi
    else
        info "No local Python $PYTHON_REQUEST; uv will download a managed interpreter during sync."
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

# GPU note: PyOpenGL talks to the system EGL/GL libraries, which no Python
# installer can provide. Missing them costs speed, never correctness: the
# rasterizer falls back to the CPU backend (see PSD_RASTER_BACKEND).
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
echo "  - Config : $XDG_CONFIG_DIR"
echo "  - Data   : $XDG_DATA_ROOT"
echo "  - Cache  : $XDG_CACHE_DIR"
echo "  - State  : $XDG_STATE_DIR"
echo "  - Videos : $XDG_VIDEOS_DIR"
echo "  - Bin    : $BIN_DIR"

# Clean old in-tree .venv before setup; step 6 re-links it
if [[ -L "$REPO_ROOT/.venv" ]]; then
    rm -f "$REPO_ROOT/.venv"
elif [[ -e "$REPO_ROOT/.venv" ]]; then
    warn "$REPO_ROOT/.venv is a real directory; removing it (the venv lives in XDG Data)."
    rm -rf "$REPO_ROOT/.venv"
fi

# ==============================================================================
# 3. Locked Environment Sync into the XDG venv
# ==============================================================================
header "3. Syncing the locked environment into $VENV_DIR"

VENV_PYTHON="$VENV_DIR/bin/python"

if [[ "$REINSTALL" -eq 1 ]] && [[ -d "$VENV_DIR" ]]; then
    info "Purging existing XDG virtual environment at $VENV_DIR (--reinstall)..."
    rm -rf "$VENV_DIR"
fi

if [[ ! -f "uv.lock" ]]; then
    error "No uv.lock next to pyproject.toml in $REPO_ROOT."
    info "Recover it from git (the lock is committed) or create it with 'uv lock'."
    exit 1
fi

# UV_PROJECT_ENVIRONMENT is exported at the top of this script; it is how
# AGENTS.md points uv at the shared XDG venv.
SYNC_ARGS=(sync --locked --python "$PYTHON_REQUEST")
if [[ "$NO_EDITABLE" -eq 1 ]]; then
    SYNC_ARGS+=(--no-editable)
fi

info "Running: uv ${SYNC_ARGS[*]} (in $REPO_ROOT)"
if ! uv "${SYNC_ARGS[@]}"; then
    error "uv sync --locked failed."
    info "If it reports lock drift, the lock and pyproject.toml disagree: fix the"
    info "metadata and re-run 'uv lock' in a commit, do not work around it with a"
    info "plain 'uv sync'. If a stale venv is the problem, re-run with --reinstall."
    exit 1
fi
success "Locked environment installed at $VENV_DIR"

if [[ "$DEV_MODE" -eq 1 ]]; then
    info "Adding developer lint/security tools (--dev)..."
    # The lock carries only the runtime and test set, so the lint/security tools go in
    # beside it, unpinned: `.github/workflows/ci.yml` installs its own pinned copies in
    # the lint and security jobs and this script must not become a fifth copy.
    # `uv sync` prunes them, so re-run this script after a plain sync.
    uv pip install --python "$VENV_PYTHON" ruff mypy bandit
    success "Developer tools installed (ruff, mypy, bandit)"
fi

# ==============================================================================
# 4. CLI Symlinks Setup (~/.local/bin)
# ==============================================================================
if [[ "$CREATE_SYMLINKS" -eq 1 ]]; then
    header "4. Setting Up Global CLI Commands ($BIN_DIR)"
    mkdir -p "$BIN_DIR"

    COMMANDS=("psd-timelapse" "psd" "psd-api")
    for cmd in "${COMMANDS[@]}"; do
        SRC_EXE="$VENV_DIR/bin/$cmd"
        DEST_EXE="$BIN_DIR/$cmd"

        if [[ -f "$SRC_EXE" ]]; then
            ln -sf "$SRC_EXE" "$DEST_EXE"
            success "Linked $DEST_EXE -> $SRC_EXE"
        else
            warn "Executable $SRC_EXE not found; skipping link."
        fi
    done

    # Clean legacy/removed psd-mcp symlink if present
    if [[ -L "$BIN_DIR/psd-mcp" ]] || [[ -f "$BIN_DIR/psd-mcp" ]]; then
        rm -f "$BIN_DIR/psd-mcp"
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
# 5. Workspace Initialization (.psdtimelapse -> XDG Data, .venv -> XDG Venv)
# ==============================================================================
header "5. Initializing Workspace Symlink"

CLI_EXEC="$VENV_DIR/bin/psd-timelapse"
if [[ -x "$CLI_EXEC" ]]; then
    info "Initializing workspace symlink (.psdtimelapse -> XDG Data)..."
    "$CLI_EXEC" init "$REPO_ROOT" >/dev/null 2>&1 || true
    success "Local workspace initialized (.psdtimelapse linked to XDG Data)"
fi

# Ensure in-tree .venv is a symlink pointing to XDG venv for tools/IDEs/agents
rm -rf "$REPO_ROOT/.venv"
ln -sf "$VENV_DIR" "$REPO_ROOT/.venv"
success "In-tree .venv symlinked -> $VENV_DIR"

# Write UV_PROJECT_ENVIRONMENT to .env if not already present
if [[ ! -f "$REPO_ROOT/.env" ]] || ! grep -q "UV_PROJECT_ENVIRONMENT" "$REPO_ROOT/.env"; then
    echo "UV_PROJECT_ENVIRONMENT=\"$VENV_DIR\"" >> "$REPO_ROOT/.env"
    success ".env updated with UV_PROJECT_ENVIRONMENT"
fi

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

PSD_TOOLS_VER="$(uv pip list --python "$VENV_PYTHON" 2>/dev/null | awk '/^psd-tools/{print $2}')"
if [[ -n "${PSD_TOOLS_VER:-}" ]]; then
    info "Installed psd-tools: $PSD_TOOLS_VER (whatever uv.lock pinned)"
fi

# ==============================================================================
# Summary
# ==============================================================================
printf "\n%s%s========================================================================%s\n" "$BOLD" "$GREEN" "$RESET"
printf "%s%s[✓] PSD Timelapse installation complete! (100%% XDG Compliant)%s\n" "$BOLD" "$GREEN" "$RESET"
printf "%s%s========================================================================%s\n\n" "$BOLD" "$GREEN" "$RESET"

echo "XDG Directory Layout:"
echo "  - Venv & Data: $VENV_DIR"
echo "  - Binaries   : $BIN_DIR"
echo "  - Config     : $XDG_CONFIG_DIR"
echo "  - Cache      : $XDG_CACHE_DIR"
echo "  - Logs/State : $XDG_STATE_DIR"
echo "  - Videos     : $XDG_VIDEOS_DIR"
echo ""
echo "Environment: uv.lock installed with 'uv sync --locked'"
if [[ "$NO_EDITABLE" -eq 1 ]]; then
    echo "  - Project  : built snapshot (edits in $REPO_ROOT need a re-run)"
else
    echo "  - Project  : editable install of $REPO_ROOT"
fi
echo "  - GPU      : optional system EGL/GL libraries; the CPU raster backend is the fallback"
echo ""
echo "CLI Commands:"
echo "  - psd-timelapse   : Core PSD to MP4 rendering & diagnostics"
echo "  - psd-api         : Local Web API server"
echo ""
echo "Quick Test / Examples:"
echo "  1) Render PSD to MP4 video:"
echo "     psd-timelapse system run input.psd --output output.mp4"
echo ""
echo "  2) Inspect PSD layer structure:"
echo "     psd-timelapse scripting parse input.psd"
echo ""
echo "  3) View CLI help & options:"
echo "     psd-timelapse --help"
echo ""

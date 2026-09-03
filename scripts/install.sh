#!/usr/bin/env bash
# ==============================================================================
# PSD Timelapse - Automated Installer Script (XDG-Compliant)
# ==============================================================================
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

# Configuration variables & Defaults
DEV_MODE=0
EDITABLE_MODE=0
REINSTALL=0
CREATE_SYMLINKS=1
CHECK_ONLY=0
BIN_DIR="$XDG_BIN_DIR"
VENV_DIR="$XDG_VENV_DIR"
PYTHON_BIN="python3"

show_help() {
    cat << 'EOF'
PSD Timelapse Engine - Automated Installer (Strict XDG Standard)

Usage:
  ./scripts/install.sh [OPTIONS]

Options:
  --dev             Install developer & test dependencies (pytest, ruff, mypy, bandit, etc.)
  --editable        Install in editable mode (-e) so code changes take effect immediately
  --reinstall       Clean existing XDG installation and reinstall completely from scratch
  --no-symlink      Do not create symlinks in ~/.local/bin
  --bin-dir <path>  Target directory for CLI symlinks (default: $XDG_BIN_HOME or ~/.local/bin)
  --python <path>   Path to Python 3 binary (default: python3)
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
  ./scripts/install.sh                # Install PSD Timelapse standalone into XDG venv
  ./scripts/install.sh --editable     # Install in editable mode for active development
  ./scripts/install.sh --reinstall    # Purge old install and reinstall cleanly
  ./scripts/install.sh --dev          # Install with developer tools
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
        --editable)
            EDITABLE_MODE=1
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
                error "Argument --python requires a binary name/path"
                exit 1
            fi
            PYTHON_BIN="$2"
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

# Check Python executable
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    error "Python executable '$PYTHON_BIN' not found."
    info "Please install Python 3 (>= 3.11, recommended >= 3.14):"
    echo "  - Ubuntu/Debian: sudo apt update && sudo apt install -y python3 python3-venv python3-pip"
    echo "  - Arch Linux:    sudo pacman -S python python-pip"
    echo "  - Fedora:        sudo dnf install python3 python3-pip"
    MISSING_REQ=1
else
    PY_VER_RAW="$("$PYTHON_BIN" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")' 2>/dev/null || echo "0.0.0")"
    PY_MAJOR="$("$PYTHON_BIN" -c 'import sys; print(sys.version_info.major)' 2>/dev/null || echo "0")"
    PY_MINOR="$("$PYTHON_BIN" -c 'import sys; print(sys.version_info.minor)' 2>/dev/null || echo "0")"

    if [[ "$PY_MAJOR" -lt 3 ]] || { [[ "$PY_MAJOR" -eq 3 ]] && [[ "$PY_MINOR" -lt 11 ]]; }; then
        error "Python version $PY_VER_RAW is too old. Requires Python >= 3.11 (target: 3.14+)."
        MISSING_REQ=1
    else
        success "Python found: $PYTHON_BIN (version $PY_VER_RAW)"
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

# Check venv module capability
if [[ "$MISSING_REQ" -eq 0 ]]; then
    if ! "$PYTHON_BIN" -c "import venv" >/dev/null 2>&1; then
        error "Python 'venv' module is missing."
        info "Please install python3-venv:"
        echo "  - Ubuntu/Debian: sudo apt install -y python3-venv"
        MISSING_REQ=1
    else
        success "Python venv module is available"
    fi
fi

if [[ "$MISSING_REQ" -ne 0 ]]; then
    error "Cannot proceed due to missing prerequisite dependencies."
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

# Clean old in-tree .venv before setup
if [[ -e "$REPO_ROOT/.venv" ]] || [[ -L "$REPO_ROOT/.venv" ]]; then
    rm -rf "$REPO_ROOT/.venv"
fi

# ==============================================================================
# 3. XDG Virtual Environment Setup
# ==============================================================================
header "3. Setting Up XDG Virtual Environment ($VENV_DIR)"

VENV_PYTHON="$VENV_DIR/bin/python"

if [[ "$REINSTALL" -eq 1 ]] && [[ -d "$VENV_DIR" ]]; then
    info "Purging existing XDG virtual environment at $VENV_DIR (--reinstall)..."
    rm -rf "$VENV_DIR"
fi

if [[ ! -d "$VENV_DIR" ]] || [[ ! -f "$VENV_PYTHON" ]]; then
    info "Creating clean XDG virtual environment at $VENV_DIR..."
    mkdir -p "$(dirname "$VENV_DIR")"
    "$PYTHON_BIN" -m venv "$VENV_DIR"
    success "XDG Virtual environment created at $VENV_DIR"
else
    info "Using existing XDG virtual environment at $VENV_DIR"
fi

# Determine package installer (uv or pip)
USE_UV=0
if command -v uv >/dev/null 2>&1; then
    USE_UV=1
    info "Found 'uv' package manager - using fast installation mode"
fi

# Upgrade pip, wheel, setuptools inside XDG venv
info "Upgrading pip, wheel, setuptools in XDG environment..."
if [[ "$USE_UV" -eq 1 ]]; then
    uv pip install --python "$VENV_PYTHON" --upgrade pip setuptools wheel >/dev/null 2>&1 || true
else
    "$VENV_PYTHON" -m pip install --upgrade pip setuptools wheel --quiet
fi
success "Packaging tools updated"

# ==============================================================================
# 4. Installing Dependencies & PSD Timelapse
# ==============================================================================
header "4. Installing Dependencies into XDG Environment"

if [[ -f "$REPO_ROOT/requirements.txt" ]]; then
    info "Installing dependencies from requirements.txt..."
    INSTALL_OK=0
    if [[ "$USE_UV" -eq 1 ]]; then
        if uv pip install --python "$VENV_PYTHON" -r "$REPO_ROOT/requirements.txt"; then
            INSTALL_OK=1
        fi
    else
        if "$VENV_PYTHON" -m pip install -r "$REPO_ROOT/requirements.txt"; then
            INSTALL_OK=1
        fi
    fi

    if [[ "$INSTALL_OK" -eq 0 ]]; then
        warn "Full requirements installation had a build warning (e.g. optional C-extension like moderngl without system headers)."
        info "Installing core requirements (PyOpenGL/EGL and CPU rasterization backend active)..."
        TMP_REQ="$(mktemp)"
        grep -v "moderngl" "$REPO_ROOT/requirements.txt" > "$TMP_REQ"
        if [[ "$USE_UV" -eq 1 ]]; then
            uv pip install --python "$VENV_PYTHON" -r "$TMP_REQ"
        else
            "$VENV_PYTHON" -m pip install -r "$TMP_REQ"
        fi
        rm -f "$TMP_REQ"
    fi
    success "Core requirements installed"
fi

if [[ "$DEV_MODE" -eq 1 ]]; then
    info "Installing development & test tools (--dev)..."
    DEV_PACKAGES=(
        "pytest>=8.0.0"
        "pytest-asyncio>=0.21.0"
        "pytest-benchmark>=5.0.0"
        "ruff>=0.14.0"
        "mypy>=1.15.0"
        "bandit>=1.8.0"
    )
    if [[ "$USE_UV" -eq 1 ]]; then
        uv pip install --python "$VENV_PYTHON" "${DEV_PACKAGES[@]}"
    else
        "$VENV_PYTHON" -m pip install "${DEV_PACKAGES[@]}"
    fi
    success "Development tools installed"
fi

if [[ "$EDITABLE_MODE" -eq 1 ]]; then
    info "Installing PSD Timelapse package in editable mode (-e)..."
    INSTALL_TARGET=("-e" "$REPO_ROOT")
else
    info "Installing PSD Timelapse package into XDG environment (standalone snapshot)..."
    INSTALL_TARGET=("$REPO_ROOT")
fi

if [[ "$USE_UV" -eq 1 ]]; then
    uv pip install --python "$VENV_PYTHON" "${INSTALL_TARGET[@]}"
else
    "$VENV_PYTHON" -m pip install "${INSTALL_TARGET[@]}"
fi
success "PSD Timelapse engine installed successfully"

# ==============================================================================
# 5. CLI Symlinks Setup (~/.local/bin)
# ==============================================================================
if [[ "$CREATE_SYMLINKS" -eq 1 ]]; then
    header "5. Setting Up Global CLI Commands ($BIN_DIR)"
    mkdir -p "$BIN_DIR"

    COMMANDS=("psd-timelapse" "psd-api")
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
# 6. Workspace Initialization (.psdtimelapse -> XDG Data, .venv -> XDG Venv)
# ==============================================================================
header "6. Initializing Workspace Symlink"

CLI_EXEC="$VENV_DIR/bin/psd-timelapse"
if [[ -f "$CLI_EXEC" ]]; then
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
# 7. Verification & Smoke Test
# ==============================================================================
header "7. Verifying Installation"

if [[ -f "$CLI_EXEC" ]]; then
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
echo "  - Venv & Data: $VENV_DIR"
echo "  - Binaries   : $BIN_DIR"
echo "  - Config     : $XDG_CONFIG_DIR"
echo "  - Cache      : $XDG_CACHE_DIR"
echo "  - Logs/State : $XDG_STATE_DIR"
echo "  - Videos     : $XDG_VIDEOS_DIR"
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

#!/usr/bin/env bash
# bump.sh — version bumper for psd-timelapse (Rust workspace)
#
# Usage:
#   bash scripts/bump.sh patch          # 0.2.1 → 0.2.2
#   bash scripts/bump.sh minor          # 0.2.1 → 0.3.0
#   bash scripts/bump.sh major          # 0.2.1 → 1.0.0
#   bash scripts/bump.sh 0.5.0          # explicit version
#   bash scripts/bump.sh --dry-run patch
#
# Options:
#   --dry-run       Show changes without applying
#   --no-commit     Skip git commit after bump
#   --no-changelog  Skip changelog generation
#   -y, --yes       Auto-confirm (no prompts)
#
# Stamps the workspace Cargo.toml version and refreshes Cargo.lock.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

# ── Config ────────────────────────────────────────────────────────────────────
PROJECT_NAME="psd-timelapse"
VERSION_FILE="${VERSION_FILE:-Cargo.toml}"
LOCK_FILE="${LOCK_FILE:-Cargo.lock}"
LOCK_CMD="cargo update --workspace --offline"
CHANGELOG="CHANGELOG.md"
CLIFF_TOML="cliff.toml"

DRY_RUN=false
NO_COMMIT=false
NO_CHANGELOG=false
AUTO=false
BUMP_TYPE=""
EXPLICIT_VERSION=""

# ── Parse args ────────────────────────────────────────────────────────────────
usage() {
  sed -n '3,19p' "$0" | sed 's/^#//; s/^ //'
  echo ""
  echo "Usage: bash scripts/bump.sh <patch|minor|major|X.Y.Z> [--dry-run] [--no-commit] [--no-changelog] [-y]"
  exit 0
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help) usage ;;
    --dry-run) DRY_RUN=true; shift ;;
    --no-commit) NO_COMMIT=true; shift ;;
    --no-changelog) NO_CHANGELOG=true; shift ;;
    -y|--yes) AUTO=true; shift ;;
    patch|minor|major) BUMP_TYPE="$1"; shift ;;
    [0-9]*.[0-9]*.[0-9]*) EXPLICIT_VERSION="$1"; shift ;;
    *) echo "Unknown option: $1" >&2; usage ;;
  esac
done

if [[ -z "$BUMP_TYPE" && -z "$EXPLICIT_VERSION" ]]; then
  echo "Usage: bump.sh <patch|minor|major|X.Y.Z>" >&2
  exit 1
fi

# ── Helpers ───────────────────────────────────────────────────────────────────

current_version() {
  # Read [workspace.package] version first, fall back to [package]
  awk '/^\[workspace\.package\]/{inblock=1} /^\[package\]/{if(!inblock) exit} inblock && /^version *= *"/{match($0,/"([^"]+)"/,a); print a[1]; exit}' "$VERSION_FILE" 2>/dev/null \
    || grep -m1 '^version' "$VERSION_FILE" | sed -E 's/^version *= *"([^"]+)".*$/\1/'
}

bump_version() {
  local cur="$1" type="$2"
  IFS='.' read -r major minor patch <<< "${cur//[^0-9.]}"
  major="${major:-0}"; minor="${minor:-0}"; patch="${patch:-0}"
  case "$type" in
    patch) patch=$((patch + 1)) ;;
    minor) minor=$((minor + 1)); patch=0 ;;
    major) major=$((major + 1)); minor=0; patch=0 ;;
    *) echo "Invalid bump type: $type" >&2; return 1 ;;
  esac
  echo "${major}.${minor}.${patch}"
}

latest_tag() {
  git tag --merged HEAD --sort=-v:refname 2>/dev/null | grep -E '^v?[0-9]' | head -1 || true
}

stamp_version() {
  local ver="$1"
  # Only the [workspace.package] version line is stamped: it is the sole
  # version declaration in the workspace manifest.
  sed -i -E "s/^version *= *\"[^\"]*\"/version = \"${ver}\"/" "$VERSION_FILE"
  if [[ -f "VERSION" ]]; then
    echo "$ver" > "VERSION"
  fi
}

generate_changelog() {
  local ver="$1"
  if [[ ! -f "$CHANGELOG" ]]; then
    echo "# Changelog" > "$CHANGELOG"
  fi

  if command -v git-cliff >/dev/null 2>&1 && [[ -f "$CLIFF_TOML" ]]; then
    git-cliff --unreleased --tag "$ver" --prepend "$CHANGELOG"
  else
    local date last_tag range
    date="$(date -u +%Y-%m-%d)"
    last_tag="$(latest_tag)"
    if [[ -n "$last_tag" ]]; then
      range="${last_tag}..HEAD"
    else
      range="HEAD"
    fi

    {
      echo "## ${ver} (${date})"
      echo ""
      git log "$range" --pretty=format:'- %s' 2>/dev/null | grep -vE '^(chore|docs|test|refactor|ci|Merge)' | head -30
      echo ""
    } | cat - "$CHANGELOG" > /tmp/changelog_new
    # Sweep the new release block under the existing header line.
    {
      head -1 "$CHANGELOG"
      tail -n +2 /tmp/changelog_new
    } > /tmp/changelog_merged
    mv /tmp/changelog_merged "$CHANGELOG"
    rm -f /tmp/changelog_new
  fi

  if [[ -f "scripts/changelog.sh" ]]; then
    bash scripts/changelog.sh
  fi
}

sync_lockfile() {
  if [[ -z "$LOCK_CMD" ]]; then
    echo "  · No lock command configured — skipping"
    return
  fi
  if [[ -z "$LOCK_FILE" || ! -f "$LOCK_FILE" ]]; then
    echo "  · No lock file ($LOCK_FILE) — skipping"
    return
  fi
  if ! command -v "${LOCK_CMD%% *}" &>/dev/null; then
    echo "  · ${LOCK_CMD%% *} not installed — skipping lock sync"
    return
  fi
  $LOCK_CMD 2>/dev/null || true
  if git diff --quiet "$LOCK_FILE" 2>/dev/null; then
    echo "  ✓ $LOCK_FILE unchanged"
  else
    git add "$LOCK_FILE"
    echo "  ✓ Regenerated $LOCK_FILE for $NEW"
  fi
}

# ── Resolve version ───────────────────────────────────────────────────────────

if [[ ! -f "$VERSION_FILE" ]]; then
  echo "Version file not found: $VERSION_FILE" >&2
  exit 1
fi

CUR="$(current_version)"
if ! [[ "$CUR" =~ ^[0-9]+(\.[0-9]+)*$ ]]; then
  echo "Cannot parse current version: '$CUR' from $VERSION_FILE" >&2
  exit 1
fi

if [[ -n "$BUMP_TYPE" ]]; then
  NEW="$(bump_version "$CUR" "$BUMP_TYPE")"
else
  NEW="$EXPLICIT_VERSION"
fi

echo ""
echo "  Project:  $PROJECT_NAME"
echo "  Current:  $CUR"
echo "  New:      $NEW"
echo ""

if $DRY_RUN; then
  echo "[DRY-RUN] Would update: $VERSION_FILE, $CHANGELOG"
  exit 0
fi

if [[ "$AUTO" = false ]]; then
  read -rp "Bump to $NEW? [Y/n] " ans
  [[ "$ans" =~ ^[nN] ]] && { echo "Aborted."; exit 0; }
fi

# ── Apply ─────────────────────────────────────────────────────────────────────

stamp_version "$NEW"
echo "  ✓ Updated $VERSION_FILE: $NEW"

if ! $NO_CHANGELOG; then
  generate_changelog "$NEW"
  echo "  ✓ Updated $CHANGELOG"
fi

sync_lockfile "$NEW"

# ── Commit ────────────────────────────────────────────────────────────────────

if [[ "$NO_COMMIT" = false ]]; then
  git add "$VERSION_FILE" "$CHANGELOG" 2>/dev/null || true
  [[ -f "$CLIFF_TOML" ]] && git add "$CLIFF_TOML" 2>/dev/null || true
  [[ -f "scripts/bump.sh" ]] && git add "scripts/bump.sh"
  [[ -n "$LOCK_FILE" && -f "$LOCK_FILE" ]] && git add "$LOCK_FILE" 2>/dev/null || true
  if git diff --cached --quiet; then
    echo "  No version files changed — nothing to commit"
  else
    git commit -m "chore(release): $NEW"
    echo "  ✓ Committed"
  fi
fi

echo ""
echo "  Done: $CUR → $NEW"

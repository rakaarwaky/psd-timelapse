#!/usr/bin/env bash
# bump.sh — version bumper for psd-timelapse (Rust workspace + TS packages)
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
# The Python toolchain (uv, pyproject.toml, uv.lock, modules/) was removed in
# the PR 10 Rust migration; this script now stamps the workspace Cargo.toml
# version and the TS package version only.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

# ── Config ────────────────────────────────────────────────────────────────────
PROJECT_NAME="psd-timelapse"
VERSION_FILE="${VERSION_FILE:-Cargo.toml}"
LOCK_FILE="${LOCK_FILE:-Cargo.lock}"
LOCK_CMD=""
BUILD_CMD="cargo build --workspace"
CLI_ENTRY="${CLI_ENTRY:-psd-timelapse --help}"
DIST_DIR="${DIST_DIR:-dist}"
CHANGELOG="CHANGELOG.md"
CLIFF_TOML="cliff.toml"
TS_VERSION_FILE="${TS_VERSION_FILE:-packages/package.json}"
TS_LOCK_FILE="${TS_LOCK_FILE:-packages/package-lock.json}"

DRY_RUN=false
NO_COMMIT=false
NO_CHANGELOG=false
AUTO=false
BUMP_TYPE=""
EXPLICIT_VERSION=""

# ── Parse args ────────────────────────────────────────────────────────────────
usage() {
  sed -n '3,17p' "$0" | sed 's/^#//; s/^ //'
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
  case "$VERSION_FILE" in
    pyproject.toml)
      grep -m1 '^version' "$VERSION_FILE" | sed -E 's/^version *= *"([^"]+)".*$/\1/'
      ;;
    Cargo.toml)
      # Read [workspace.package] version first, fall back to [package]
      awk '/^\[workspace\.package\]/{inblock=1} /^\[package\]/{if(!inblock) exit} inblock && /^version *= *"/{match($0,/"([^"]+)"/,a); print a[1]; exit}' "$VERSION_FILE" 2>/dev/null \
        || grep -m1 '^version' "$VERSION_FILE" | sed -E 's/^version *= *"([^"]+)".*$/\1/'
      ;;
    package.json)
      python3 -c "import json; print(json.load(open('$VERSION_FILE'))['version'])"
      ;;
    VERSION|version.txt)
      head -1 "$VERSION_FILE" | tr -d '[:space:]'
      ;;
    *)
      grep -m1 -E '^version|^__version__|^VERSION' "$VERSION_FILE" | sed -E 's/.*["=:] *"?([0-9][^"]*)".*/\1/'
      ;;
  esac
}

ts_current_version() {
  [[ -f "$TS_VERSION_FILE" ]] || return 0
  python3 -c "import json; print(json.load(open('$TS_VERSION_FILE')).get('version',''))" 2>/dev/null || true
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
  case "$VERSION_FILE" in
    pyproject.toml)
      sed -i -E "s/^version *= *\"[^\"]*\"/version = \"${ver}\"/" "$VERSION_FILE"
      ;;
    Cargo.toml)
      sed -i -E "s/^version *= *\"[^\"]*\"/version = \"${ver}\"/" "$VERSION_FILE"
      if [[ -f "VERSION" ]]; then
        echo "$ver" > "VERSION"
      fi
      ;;
    package.json)
      python3 -c "
import json
with open('$VERSION_FILE') as f: data = json.load(f)
data['version'] = '$ver'
with open('$VERSION_FILE', 'w') as f: json.dump(data, f, indent=2, ensure_ascii=False); f.write('\n')
"
      ;;
    VERSION|version.txt)
      echo "$ver" > "$VERSION_FILE"
      ;;
    *)
      echo "Unknown version file format: $VERSION_FILE" >&2
      grep -q "$ver" "$VERSION_FILE" || sed -i -E "s/^[[:space:]]*(version|__version__|VERSION)[[:space:]]*=.*/\1 = \"${ver}\"/" "$VERSION_FILE"
      ;;
  esac
}

ts_stamp_version() {
  local ver="$1"
  [[ -f "$TS_VERSION_FILE" ]] || return 0
  python3 -c "
import json
with open('$TS_VERSION_FILE') as f: data = json.load(f)
data['version'] = '$ver'
with open('$TS_VERSION_FILE', 'w') as f: json.dump(data, f, indent=2, ensure_ascii=False); f.write('\n')
"
  if [[ -f "$TS_LOCK_FILE" ]]; then
    python3 -c "
import json
with open('$TS_LOCK_FILE') as f: data = json.load(f)
data['version'] = '$ver'
data['packages'][''] = data['packages'].get('', {})
data['packages']['']['version'] = '$ver'
with open('$TS_LOCK_FILE', 'w') as f: json.dump(data, f, indent=2, ensure_ascii=False); f.write('\n')
"
  fi
}

stamp_modules() {
  local ver="$1"
  for f in $MODULE_VERSION_FILES; do
    [[ -f "$f" ]] || continue
    sed -i -E "s/^version *= *\"[^\"]*\"/version = \"${ver}\"/" "$f"
    echo "  ✓ Updated $f: $ver"
  done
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
    python3 -c "
with open('/tmp/changelog_new') as f: new = f.read()
with open('$CHANGELOG') as f: old = f.read()
lines = old.split('\n', 1)
header = lines[0] + '\n'
rest = lines[1] if len(lines) > 1 else ''
entries = new.split('\n', 1)
body = entries[1] if len(entries) > 1 else ''
with open('$CHANGELOG', 'w') as f: f.write(header + body + rest)
"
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
  echo "[DRY-RUN] Would update: $VERSION_FILE, $TS_VERSION_FILE, $MODULE_VERSION_FILES, $CHANGELOG"
  exit 0
fi

if [[ "$AUTO" = false ]]; then
  read -rp "Bump to $NEW? [Y/n] " ans
  [[ "$ans" =~ ^[nN] ]] && { echo "Aborted."; exit 0; }
fi

# ── Apply ─────────────────────────────────────────────────────────────────────

stamp_version "$NEW"
echo "  ✓ Updated $VERSION_FILE: $NEW"
ts_stamp_version "$NEW"
echo "  ✓ Updated $TS_VERSION_FILE: $NEW"
stamp_modules "$NEW"

if ! $NO_CHANGELOG; then
  generate_changelog "$NEW"
  echo "  ✓ Updated $CHANGELOG"
fi

sync_lockfile "$NEW"

# ── Commit ────────────────────────────────────────────────────────────────────

if [[ "$NO_COMMIT" = false ]]; then
  git add "$VERSION_FILE" "$TS_VERSION_FILE" "$TS_LOCK_FILE" "$CHANGELOG" $MODULE_VERSION_FILES 2>/dev/null || true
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
#!/usr/bin/env bash
set -euo pipefail
VERSION="${1:?usage: bump.sh <version>}"
CHANGELOG="CHANGELOG.md"

# 1. stamp version (root and all modules)
sed -i -E 's/^version = .*/version = "'"$VERSION"'"/' pyproject.toml
sed -i -E 's/^version = .*/version = "'"$VERSION"'"/' modules/*/pyproject.toml

# 2. update uv.lock
if command -v uv >/dev/null 2>&1 && [ -f uv.lock ]; then
  uv lock
fi

# 3. changelog via git-cliff
git-cliff --tag "$VERSION" --output "$CHANGELOG"

# 4. commit
git add pyproject.toml modules/*/pyproject.toml "$CHANGELOG" cliff.toml uv.lock scripts/bump.sh 2>/dev/null || true
git commit -m "chore(release): $VERSION"

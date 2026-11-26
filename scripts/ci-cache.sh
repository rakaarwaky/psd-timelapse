#!/usr/bin/env bash
# ci-cache.sh — host-side dependency cache for the self-hosted runner.
#
# GitHub-hosted runners cache node_modules / .venv in their per-run workdir;
# on a self-hosted runner the workdir is wiped by `actions/checkout` between
# runs, so we persist the two expensive artifacts (packages/node_modules and
# the project .venv) to a stable host directory, keyed on their lockfile
# hashes. Restore is a tar extraction; save repacks only when the key
# changed. No network, no GitHub cache quota — it lives on this machine.
#
# Usage (from a job step, repo-root CWD):
#   bash scripts/ci-cache.sh restore   # before install steps
#   bash scripts/ci-cache.sh save      # after install steps
#
# Honours the GITHUB env so the cache is per-repo. Cache root:
#   $PSD_CI_CACHE_DIR (default: $HOME/.cache/psd-ci)

set -euo pipefail

action="${1:-restore}"
cache_root="${PSD_CI_CACHE_DIR:-$HOME/.cache/psd-ci}"
repo="psd-timelapse"
dir="$cache_root/$repo"
mkdir -p "$dir"

lockfile_web="packages/package-lock.json"
lockfile_py="uv.lock"

# Key = hash of the two lockfiles that determine the dep trees.
key() {
  if [ -f "$lockfile_web" ] && [ -f "$lockfile_py" ]; then
    cat "$lockfile_web" "$lockfile_py" | sha256sum | awk '{print $1}'
  else
    echo "missing"
  fi
}

current_key="$(key)"

restore() {
  if [ ! -f "$dir/$current_key" ]; then
    echo "::group::ci-cache: no cached $current_key, installing fresh"
    echo "::endgroup::"
    return 0
  fi
  echo "::group::ci-cache: restoring $current_key"
  if [ -f "$dir/$current_key.node" ]; then
    mkdir -p packages
    tar -xzf "$dir/$current_key.node" -C packages/ && \
      echo "restored packages/node_modules"
  else
    echo "no node_modules cache; will install"
  fi
  if [ -f "$dir/$current_key.venv" ]; then
    tar -xzf "$dir/$current_key.venv" -C . && \
      echo "restored .venv"
  else
    echo "no .venv cache; will sync"
  fi
  echo "::endgroup::"
}

save() {
  echo "::group::ci-cache: saving $current_key"
  if [ -d packages/node_modules ]; then
    tar -C packages -czf "$dir/$current_key.node" node_modules
    echo "saved packages/node_modules ($(du -h "$dir/$current_key.node" | awk '{print $1}'))"
  else
    echo "no packages/node_modules to save"
  fi
  if [ -d .venv ]; then
    # Exclude the heavy interpreter binaries; uv re-links them on demand.
    tar -C . --exclude='.venv/lib/python*/site-packages/_sounddevice*' \
        -czf "$dir/$current_key.venv" .venv
    echo "saved .venv ($(du -h "$dir/$current_key.venv" | awk '{print $1}'))"
  else
    echo "no .venv to save"
  fi
  echo "::endgroup::"
}

case "$action" in
  restore) restore ;;
  save)    save ;;
  *)
    echo "usage: $0 {restore|save}" >&2; exit 2 ;;
esac

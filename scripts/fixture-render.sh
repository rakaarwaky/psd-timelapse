#!/usr/bin/env bash
# Render a fixture PSD to MP4 using the project CLI.
#
# Default input  : fixtures/sycan-front-shirt.psd
# Default output : the CLI's own default (per-PSD timestamped XDG dir).
#
# Usage:
#   ./scripts/fixture-render.sh
#   ./scripts/fixture-render.sh fixtures/sycan-pants.psd
#   ./scripts/fixture-render.sh /tmp/custom.psd -o /tmp/out.mp4

set -u

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

RED=$'\033[0;31m'
GREEN=$'\033[0;32m'
BOLD=$'\033[1m'
RESET=$'\033[0m'

PSD_PATH="fixtures/sycan-front-shirt.psd"
OUTPUT_PATH=""

usage() {
    cat <<EOF
Usage: $(basename "$0") [input.psd] [-o|--output output.mp4]

Defaults:
  input  : fixtures/sycan-front-shirt.psd
  output : CLI default (per-PSD timestamped XDG dir)
EOF
    exit 1
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
    usage
fi

i=1
while [[ $i -le $# ]]; do
    arg="${!i}"
    case "$arg" in
        -o|--output)
            i=$((i + 1))
            OUTPUT_PATH="${!i:-}"
            ;;
        -*)
            printf '%sUnknown flag: %s%s\n' "$BOLD" "$arg" "$RESET" >&2
            usage
            ;;
        *)
            PSD_PATH="$arg"
            ;;
    esac
    i=$((i + 1))
done

if [[ -z "$PSD_PATH" ]]; then
    printf '%sMissing input path.%s\n' "$BOLD" "$RESET" >&2
    usage
fi

if [[ ! -f "$PSD_PATH" ]]; then
    printf '%sInput PSD not found: %s%s\n' "$RED" "$PSD_PATH" "$RESET" >&2
    exit 1
fi

args=(render "$PSD_PATH")
if [[ -n "$OUTPUT_PATH" ]]; then
    args+=(-o "$OUTPUT_PATH")
fi

printf '%sFixture render%s\n' "$BOLD" "$RESET"
printf '  input  : %s\n' "$PSD_PATH"
if [[ -n "$OUTPUT_PATH" ]]; then
    printf '  output : %s\n' "$OUTPUT_PATH"
else
    printf '  output : CLI default\n'
fi

set +e
psd-timelapse "${args[@]}"
status=$?
set -e

if [[ $status -ne 0 ]]; then
    printf '%sFixture render FAILED%s\n' "$RED" "$RESET" >&2
    exit $status
fi

printf '%sFixture render OK%s\n' "$GREEN" "$RESET"

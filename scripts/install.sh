#!/usr/bin/env bash
# Build this repository's Isabelle backend and regenerate the pinned CPC input.
set -euo pipefail
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "${script_dir}/generate.py" "$@"

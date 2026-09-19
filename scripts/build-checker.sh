#!/usr/bin/env bash
# Build the Isabelle-exported CPC command-line executable.
set -euo pipefail

case "${1:-}" in
  -h|--help)
    cat <<'USAGE'
Usage: scripts/build-checker.sh [ISABELLE-BUILD-OPTION]...

Build Cpc_Runtime, export its Standard ML checker, and compile build/iogos
with Isabelle's bundled Poly/ML compiler. Requires Isabelle2025-2, Python 3,
and a C++ linker (g++) with GMP development files. Extra options go to
isabelle build.

Examples:
  scripts/build-checker.sh
  scripts/build-checker.sh -o threads=4
  build/iogos --fuel 10000 test/cpc/contradiction.cpc
USAGE
    exit 0 ;;
esac

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "${script_dir}/.." && pwd)"
# shellcheck source=isabelle-env.sh
source "${script_dir}/isabelle-env.sh"
isabelle="$(iogos_find_isabelle)"

cd "$repo_root"
"$isabelle" build -d . -e -j 1 -o threads=2 "$@" Cpc_Runtime
python3 Cpc/Runtime/generate_syntax.py build/Syntax.ML
polyml_home="$("$isabelle" getenv -b POLYML_HOME)"
ml_platform="$("$isabelle" getenv -b ISABELLE_PLATFORM64)"
ml_home="$polyml_home/$ml_platform"
if [[ ! -x "$ml_home/polyc" ]]; then
  echo "error: no Poly/ML compiler at $ml_home/polyc" >&2
  exit 1
fi

# The native core is cached by exported-source and compiler hashes. Reader
# edits only recompile the frontend. Proof text is always read as data.
exec python3 Cpc/Runtime/build_native.py "$ml_home"

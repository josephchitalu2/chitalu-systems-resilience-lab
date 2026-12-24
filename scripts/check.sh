#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

python -m compileall -q $(find resilience tests -type f -name '*.py' -print)
python -m unittest discover -s tests -v
git diff --check

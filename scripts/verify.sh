#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
(
  cd "$ROOT/backend"
  python -m pytest -q
)
if [ -d "$ROOT/frontend/node_modules" ]; then
  (cd "$ROOT/frontend" && npm run typecheck && npm run build)
else
  echo "frontend/node_modules not found: run 'cd frontend && npm install' then npm run typecheck/build" >&2
fi

#!/usr/bin/env bash
set -euo pipefail
APP_ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
USER_ENV="${XDG_CONFIG_HOME:-$HOME/.config}/umaru-buddy/env"
if [[ -f "$USER_ENV" ]]; then
  # Optional user-owned environment file lives outside the repository.
  set -a
  # shellcheck disable=SC1090
  source "$USER_ENV"
  set +a
fi
cd "$APP_ROOT"
PYTHON="$APP_ROOT/.venv/bin/python"
if [[ ! -x "$PYTHON" ]]; then
  PYTHON="$(command -v python3)"
fi
exec "$PYTHON" -m umaru_buddy "$@"

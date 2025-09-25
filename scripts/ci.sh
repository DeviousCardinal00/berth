#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== ruff check =="
ruff check berth tests

echo "== pytest =="
pytest -q

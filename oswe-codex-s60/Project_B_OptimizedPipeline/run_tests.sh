#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cd "$SCRIPT_DIR"

# Setup env
if [ ! -d .venv ]; then
  ./setup.sh
fi
# Activate venv
if [ -d .venv/Scripts ]; then
  source .venv/Scripts/activate
else
  source .venv/bin/activate
fi

# Run pytest
python -m pytest -q tests/test_pipeline.py

# Copy results to root aggregated folder
ROOT_DIR=$(cd ".." && pwd)
mkdir -p "$ROOT_DIR/results"
cp -f results/optimized_metrics.json "$ROOT_DIR/results/" 2>/dev/null || true
cp -f results/optimized_summary.md "$ROOT_DIR/results/" 2>/dev/null || true

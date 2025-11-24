#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
RESULTS_DIR="$ROOT_DIR/results"
mkdir -p "$RESULTS_DIR"

# Run baseline then optimized. Each run_tests.sh creates its own venv/node_modules inside project.

"$ROOT_DIR/Project_A_BaselinePipeline/run_tests.sh"
"$ROOT_DIR/Project_B_OptimizedPipeline/run_tests.sh"

# Aggregate results
python "$ROOT_DIR/aggregate_results.py"

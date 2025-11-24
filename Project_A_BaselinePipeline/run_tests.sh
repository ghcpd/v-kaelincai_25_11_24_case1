#!/bin/bash
# Project A: Baseline Pipeline Test Runner

set -e

echo "========================================"
echo "PROJECT A: BASELINE PIPELINE TESTS"
echo "========================================"

# Setup environment
if [ ! -d "venv" ]; then
    bash setup.sh
fi

# Activate virtual environment
source venv/bin/activate || . venv/Scripts/activate

# Run tests
echo "Running tests..."
python -m pytest tests/test_baseline.py -v --tb=short || python tests/test_baseline.py

echo "Tests completed!"

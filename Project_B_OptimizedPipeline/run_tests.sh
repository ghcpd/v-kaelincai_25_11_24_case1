#!/bin/bash
# Project B: Optimized Pipeline Test Runner

set -e

echo "========================================"
echo "PROJECT B: OPTIMIZED PIPELINE TESTS"
echo "========================================"

# Setup environment
if [ ! -d "venv" ]; then
    bash setup.sh
fi

# Activate virtual environment
source venv/bin/activate || . venv/Scripts/activate

# Run tests
echo "Running tests..."
python -m pytest tests/test_optimized.py -v --tb=short || python tests/test_optimized.py

echo "Tests completed!"

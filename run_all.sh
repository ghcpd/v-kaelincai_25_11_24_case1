#!/bin/bash
# Master test runner for both projects
# Runs baseline tests, optimized tests, and generates comparison report

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASELINE_DIR="$SCRIPT_DIR/Project_A_BaselinePipeline"
OPTIMIZED_DIR="$SCRIPT_DIR/Project_B_OptimizedPipeline"
SHARED_DIR="$SCRIPT_DIR/shared"
RESULTS_DIR="$SCRIPT_DIR/results"

echo "=========================================="
echo "PERFORMANCE OPTIMIZATION COMPARISON"
echo "=========================================="
echo ""

# Create results directory
mkdir -p "$RESULTS_DIR"

# Run baseline tests
echo "Step 1: Running Baseline Pipeline Tests..."
echo "==========================================="
cd "$BASELINE_DIR"
bash run_tests.sh
BASELINE_RESULTS="$BASELINE_DIR/results/baseline_results.json"

if [ ! -f "$BASELINE_RESULTS" ]; then
    echo "ERROR: Baseline tests failed to generate results"
    exit 1
fi

echo ""
echo "Baseline results: $BASELINE_RESULTS"
cp "$BASELINE_RESULTS" "$RESULTS_DIR/baseline_results.json"
cp "$BASELINE_DIR/logs/baseline_test.log" "$RESULTS_DIR/baseline_test.log" 2>/dev/null || true

# Run optimized tests
echo ""
echo "Step 2: Running Optimized Pipeline Tests..."
echo "==========================================="
cd "$OPTIMIZED_DIR"
bash run_tests.sh
OPTIMIZED_RESULTS="$OPTIMIZED_DIR/results/optimized_results.json"

if [ ! -f "$OPTIMIZED_RESULTS" ]; then
    echo "ERROR: Optimized tests failed to generate results"
    exit 1
fi

echo ""
echo "Optimized results: $OPTIMIZED_RESULTS"
cp "$OPTIMIZED_RESULTS" "$RESULTS_DIR/optimized_results.json"
cp "$OPTIMIZED_DIR/logs/optimized_test.log" "$RESULTS_DIR/optimized_test.log" 2>/dev/null || true

# Generate comparison report
echo ""
echo "Step 3: Generating Comparison Report..."
echo "========================================"
cd "$SHARED_DIR"
python compare_reporter.py \
    "$RESULTS_DIR/baseline_results.json" \
    "$RESULTS_DIR/optimized_results.json" \
    "$RESULTS_DIR/compare_report.md"

echo ""
echo "=========================================="
echo "COMPARISON COMPLETE"
echo "=========================================="
echo ""
echo "Results Summary:"
echo "- Baseline results: $RESULTS_DIR/baseline_results.json"
echo "- Optimized results: $RESULTS_DIR/optimized_results.json"
echo "- Comparison report: $RESULTS_DIR/compare_report.md"
echo "- Baseline log: $RESULTS_DIR/baseline_test.log"
echo "- Optimized log: $RESULTS_DIR/optimized_test.log"
echo ""
echo "View the comparison report:"
echo "  cat $RESULTS_DIR/compare_report.md"
echo ""

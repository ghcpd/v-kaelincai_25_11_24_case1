#!/usr/bin/env bash
set -e

BASE_DIR=$(pwd)

# Run baseline
cd Project_A_BaselinePipeline
./run_tests.sh
cd $BASE_DIR

# Run optimized version
cd Project_B_OptimizedPipeline
./run_tests.sh
cd $BASE_DIR

# Aggregate results and generate comparison report
python tools/generate_compare_report.py

echo "Comparison complete — see compare_report.md."
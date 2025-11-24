#!/usr/bin/env bash
set -e
python -m pip install -r requirements.txt
python tests/test_pipeline.py
echo 'Generated optimized metrics in results/optimized_metrics.json'

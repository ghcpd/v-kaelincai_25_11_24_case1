#!/usr/bin/env bash
set -e
python -m pip install -r requirements.txt
python src/ingest.py tests/data_small.csv || true
python tests/test_pipeline.py
echo 'Generated baseline metrics in results/baseline_metrics.json'

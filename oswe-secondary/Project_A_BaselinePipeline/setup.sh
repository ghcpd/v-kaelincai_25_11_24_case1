#!/usr/bin/env bash
# Setup for Project A — Baseline Pipeline
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cd src
npm install
cd ..

echo "Setup complete for Project A (Baseline). Activate .venv to run tests."
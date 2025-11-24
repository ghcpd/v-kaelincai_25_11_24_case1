#!/usr/bin/env bash
# Setup for Project B — Optimized Pipeline
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cd src
npm install
cd ..

echo "Setup complete for Project B (Optimized). Activate .venv to run tests."
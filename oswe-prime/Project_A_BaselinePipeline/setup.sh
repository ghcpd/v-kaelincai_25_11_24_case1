#!/usr/bin/env bash
python -m venv .venv; \
source .venv/bin/activate; \
python -m pip install --upgrade pip; \
pip install -r requirements.txt; 
# Optional: install node dependencies from PowerShell if Windows
if [ -x "$(command -v node)" ]; then echo "Node.js is available"; else echo "Node.js not found; please install Node.js >= 18"; fi

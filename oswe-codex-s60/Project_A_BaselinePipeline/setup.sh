#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
cd "$SCRIPT_DIR"

if [ ! -d .venv ]; then
  python -m venv .venv
fi
# Activate virtualenv (cross-platform)
if [ -d .venv/Scripts ]; then
  source .venv/Scripts/activate
else
  source .venv/bin/activate
fi
pip install -U pip
pip install -r requirements.txt

echo "Installing Node dependencies..."
npm install

echo "Baseline pipeline setup complete."

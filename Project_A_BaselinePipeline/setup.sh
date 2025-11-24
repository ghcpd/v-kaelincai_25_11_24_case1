#!/bin/bash

echo "=== Setting up Project A - Baseline Pipeline ==="

# Create virtual environment
python -m venv venv

# Activate virtual environment
if [ -f "venv/Scripts/activate" ]; then
    source venv/Scripts/activate
elif [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
fi

# Upgrade pip
python -m pip install --upgrade pip

# Install dependencies
pip install -r requirements.txt

# Create necessary directories
mkdir -p logs results data

# Initialize SQLite database
python src/init_db.py

echo "=== Project A setup complete ==="

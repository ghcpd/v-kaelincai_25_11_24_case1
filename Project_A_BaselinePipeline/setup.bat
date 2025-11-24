@echo off
echo === Setting up Project A - Baseline Pipeline ===

REM Create virtual environment
python -m venv venv

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Upgrade pip
python -m pip install --upgrade pip

REM Install dependencies
pip install -r requirements.txt

REM Create necessary directories
if not exist logs mkdir logs
if not exist results mkdir results
if not exist data mkdir data

REM Initialize SQLite database
python src\init_db.py

echo === Project A setup complete ===
pause

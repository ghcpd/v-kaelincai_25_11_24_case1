@echo off
REM Project A: Baseline Pipeline Setup Script (Windows)

setlocal enabledelayedexpansion

echo Setting up Project A: Baseline Pipeline...

REM Create virtual environment
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo Setup complete!

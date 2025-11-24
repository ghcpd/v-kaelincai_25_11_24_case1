@echo off
REM Project A: Baseline Pipeline Test Runner (Windows)

echo ========================================
echo PROJECT A: BASELINE PIPELINE TESTS
echo ========================================

REM Setup environment
if not exist "venv" (
    call setup.bat
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run tests
echo Running tests...
python tests\test_baseline.py

echo Tests completed!
pause

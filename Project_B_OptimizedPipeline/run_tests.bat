@echo off
REM Project B: Optimized Pipeline Test Runner (Windows)

echo ========================================
echo PROJECT B: OPTIMIZED PIPELINE TESTS
echo ========================================

REM Setup environment
if not exist "venv" (
    call setup.bat
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Run tests
echo Running tests...
python tests\test_optimized.py

echo Tests completed!
pause

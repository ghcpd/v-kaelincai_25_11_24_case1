@echo off
echo Running Baseline Pipeline Tests...
echo.

cd /d "d:\Downloads\kaelin\Claude-Sonnet-4.5\Project_A_BaselinePipeline"

REM Check if venv exists, if not use system Python
if exist "venv\Scripts\python.exe" (
    set PYTHON=venv\Scripts\python.exe
) else (
    set PYTHON=D:\package\venv310\Scripts\python.exe
)

echo Using Python: %PYTHON%
%PYTHON% --version
echo.

REM Create directories
if not exist logs mkdir logs
if not exist results mkdir results
if not exist data mkdir data

REM Initialize database
echo Initializing database...
%PYTHON% src\init_db.py

REM Run tests
echo.
echo Running tests...
%PYTHON% -m pytest tests\test_baseline.py -v --tb=short --maxfail=5

echo.
echo Tests complete!
pause

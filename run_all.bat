@echo off
REM Master test runner for both projects (Windows)
REM Runs baseline tests, optimized tests, and generates comparison report

setlocal enabledelayedexpansion

set SCRIPT_DIR=%~dp0
set BASELINE_DIR=%SCRIPT_DIR%Project_A_BaselinePipeline
set OPTIMIZED_DIR=%SCRIPT_DIR%Project_B_OptimizedPipeline
set SHARED_DIR=%SCRIPT_DIR%shared
set RESULTS_DIR=%SCRIPT_DIR%results

echo ==========================================
echo PERFORMANCE OPTIMIZATION COMPARISON
echo ==========================================
echo.

REM Create results directory
if not exist "%RESULTS_DIR%" mkdir "%RESULTS_DIR%"

REM Run baseline tests
echo Step 1: Running Baseline Pipeline Tests...
echo ===========================================
cd /d "%BASELINE_DIR%"
call run_tests.bat
set BASELINE_RESULTS=%BASELINE_DIR%\results\baseline_results.json

if not exist "%BASELINE_RESULTS%" (
    echo ERROR: Baseline tests failed to generate results
    exit /b 1
)

echo.
echo Baseline results: %BASELINE_RESULTS%
copy /Y "%BASELINE_RESULTS%" "%RESULTS_DIR%\baseline_results.json" >nul
if exist "%BASELINE_DIR%\logs\baseline_test.log" (
    copy /Y "%BASELINE_DIR%\logs\baseline_test.log" "%RESULTS_DIR%\baseline_test.log" >nul
)

REM Run optimized tests
echo.
echo Step 2: Running Optimized Pipeline Tests...
echo ===========================================
cd /d "%OPTIMIZED_DIR%"
call run_tests.bat
set OPTIMIZED_RESULTS=%OPTIMIZED_DIR%\results\optimized_results.json

if not exist "%OPTIMIZED_RESULTS%" (
    echo ERROR: Optimized tests failed to generate results
    exit /b 1
)

echo.
echo Optimized results: %OPTIMIZED_RESULTS%
copy /Y "%OPTIMIZED_RESULTS%" "%RESULTS_DIR%\optimized_results.json" >nul
if exist "%OPTIMIZED_DIR%\logs\optimized_test.log" (
    copy /Y "%OPTIMIZED_DIR%\logs\optimized_test.log" "%RESULTS_DIR%\optimized_test.log" >nul
)

REM Generate comparison report
echo.
echo Step 3: Generating Comparison Report...
echo ======================================
cd /d "%SHARED_DIR%"
python compare_reporter.py "%RESULTS_DIR%\baseline_results.json" "%RESULTS_DIR%\optimized_results.json" "%RESULTS_DIR%\compare_report.md"

echo.
echo ==========================================
echo COMPARISON COMPLETE
echo ==========================================
echo.
echo Results Summary:
echo - Baseline results: %RESULTS_DIR%\baseline_results.json
echo - Optimized results: %RESULTS_DIR%\optimized_results.json
echo - Comparison report: %RESULTS_DIR%\compare_report.md
echo - Baseline log: %RESULTS_DIR%\baseline_test.log
echo - Optimized log: %RESULTS_DIR%\optimized_test.log
echo.
echo View the comparison report:
echo   type %RESULTS_DIR%\compare_report.md
echo.
pause

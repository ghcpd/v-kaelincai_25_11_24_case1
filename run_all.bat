@echo off
echo ==============================================
echo Running Complete Performance Optimization Test
echo ==============================================
echo.

REM Create aggregated results directory
if not exist results mkdir results

echo Step 1: Running Project A - Baseline Pipeline
echo ----------------------------------------------
cd Project_A_BaselinePipeline
call setup.bat
call run_tests.bat
cd ..

echo.
echo Step 2: Running Project B - Optimized Pipeline
echo ----------------------------------------------
cd Project_B_OptimizedPipeline
call setup.bat
call run_tests.bat
cd ..

echo.
echo Step 3: Aggregating Results
echo ----------------------------------------------

REM Copy results to aggregated directory
if not exist results\baseline mkdir results\baseline
if not exist results\optimized mkdir results\optimized

xcopy /Y /Q Project_A_BaselinePipeline\results\* results\baseline\ 2>nul
xcopy /Y /Q Project_A_BaselinePipeline\logs\* results\baseline\ 2>nul

xcopy /Y /Q Project_B_OptimizedPipeline\results\* results\optimized\ 2>nul
xcopy /Y /Q Project_B_OptimizedPipeline\logs\* results\optimized\ 2>nul

echo.
echo Step 4: Generating Comparison Report
echo ----------------------------------------------

REM Use Python to generate comparison report (inline script)
python generate_comparison.py

echo.
echo ==============================================
echo All Tests Complete!
echo ==============================================
echo.
echo Results available in:
echo   - results\baseline\    (Project A results)
echo   - results\optimized\   (Project B results)
echo   - compare_report.md    (Comprehensive comparison)
echo   - results\comparison_summary.json
echo.
echo View the comparison report:
echo   type compare_report.md
pause

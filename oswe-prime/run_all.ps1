Write-Host "Running all tests (PowerShell)"
$cwd = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $cwd
# Run baseline
Push-Location Project_A_BaselinePipeline
./run_tests.ps1
Pop-Location
# Run optimized
Push-Location Project_B_OptimizedPipeline
./run_tests.ps1
Pop-Location
# Create compare
python compare_reports/generate_compare.py
Get-Content compare_report.md | Out-Host

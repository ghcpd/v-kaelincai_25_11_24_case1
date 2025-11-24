Write-Host "Run baseline tests (PowerShell)"
$ROOT = Split-Path -Parent $MyInvocation.MyCommand.Definition
# Start Node server
Start-Process -NoNewWindow -FilePath node -ArgumentList "src/server.js"
Start-Sleep -s 2
python -m pip install -r requirements.txt
python tests/test_runner.py
# metrics view
Get-Content -Path "$ROOT\results\baseline_metrics.json" | Out-String | Write-Host

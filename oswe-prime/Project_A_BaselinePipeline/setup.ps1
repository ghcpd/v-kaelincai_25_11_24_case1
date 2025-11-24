python -m venv .venv; 
.\.venv\Scripts\Activate.ps1; 
python -m pip install --upgrade pip; 
pip install -r requirements.txt; 
if (Get-Command node -ErrorAction SilentlyContinue) { Write-Host "Node.js available" } else { Write-Host "Node.js not found; please install Node.js >= 18" }
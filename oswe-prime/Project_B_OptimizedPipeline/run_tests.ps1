Write-Host "Running optimized pipeline tests"
$ROOT = Split-Path -Parent $MyInvocation.MyCommand.Definition
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
python -m grpc_tools.protoc -I./src --python_out=./src --grpc_python_out=./src ./src/ingest.proto
Start-Process -NoNewWindow -FilePath python -ArgumentList "src/processor_grpc.py --port 50051 --db processor_opt.db"
Start-Sleep -s 2
Start-Process -NoNewWindow -FilePath node -ArgumentList "src/server.js"
Start-Process -NoNewWindow -FilePath node -ArgumentList "src/worker.js"
Start-Sleep -s 3
python tests/test_runner.py

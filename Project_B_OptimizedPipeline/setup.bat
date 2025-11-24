@echo off
echo === Setting up Project B - Optimized Pipeline ===

REM Create virtual environment
python -m venv venv

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Upgrade pip
python -m pip install --upgrade pip

REM Install dependencies
pip install -r requirements.txt

REM Create necessary directories
if not exist logs mkdir logs
if not exist results mkdir results
if not exist data mkdir data
if not exist proto mkdir proto

REM Note: gRPC proto compilation requires proto file
echo Note: gRPC proto files will be generated if protoc is available
python -m grpc_tools.protoc -I.\proto --python_out=.\src --grpc_python_out=.\src .\proto\ingestion.proto 2>nul

REM Initialize SQLite database
python src\init_db.py

echo === Project B setup complete ===
pause

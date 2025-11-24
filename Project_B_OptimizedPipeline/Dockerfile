# Dockerfile for Project B - Optimized Pipeline

FROM python:3.10-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY tests/ ./tests/
COPY proto/ ./proto/

# Create directories
RUN mkdir -p logs results data

# Generate gRPC proto files (if protoc available)
RUN python -m grpc_tools.protoc -I./proto --python_out=./src --grpc_python_out=./src ./proto/ingestion.proto || echo "gRPC proto generation skipped"

# Initialize database
RUN python src/init_db.py

# Expose ports
EXPOSE 8000 50051

# Run tests by default
CMD ["pytest", "tests/test_optimized.py", "-v", "-s"]

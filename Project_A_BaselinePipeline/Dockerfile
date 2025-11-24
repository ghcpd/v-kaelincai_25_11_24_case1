# Dockerfile for Project A - Baseline Pipeline

FROM python:3.10-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY tests/ ./tests/

# Create directories
RUN mkdir -p logs results data

# Initialize database
RUN python src/init_db.py

# Run tests by default
CMD ["pytest", "tests/test_baseline.py", "-v", "-s"]

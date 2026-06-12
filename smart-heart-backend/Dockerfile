# =============================================
# SmartHeart Backend - Production Dockerfile
# =============================================
FROM python:3.11-slim

WORKDIR /app

# Install system-level dependencies required by scipy, torch, and psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    libgomp1 \
    curl \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (layer caching optimization)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Create necessary runtime directories
RUN mkdir -p storage/ecg_signals storage/failure_cases artifacts/debug

# Expose port
EXPOSE 8000

# Run API server
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
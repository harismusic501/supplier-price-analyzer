FROM python:3.12-slim

# System dependencies required by PaddleOCR, pdf2image, and OpenCV
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    poppler-utils \
    libsm6 \
    libxrender1 \
    libxext6 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Ensure imports resolve from /app (e.g. `from app.config import settings`)
ENV PYTHONPATH=/app

# Install Python dependencies first (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY app/ ./app/
COPY sql/ ./sql/

# Create output directory structure
RUN mkdir -p output/reports output/json/failed output/logs

# No default CMD — run via: docker compose exec app python app/main.py <command>

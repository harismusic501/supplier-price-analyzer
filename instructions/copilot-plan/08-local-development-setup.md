# 08 — Local Development Setup

## Host Prerequisites (already installed on your Mac)

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.14 (host) | Docker uses 3.12 |
| Docker Desktop | Latest | Required |
| Ollama | 0.17.7 | Running locally |
| qwen2.5:7b | Installed | `ollama pull qwen2.5:7b` done |

---

## Project Folder Structure

```
supplier-price-analyzer/
│
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env
├── .env.example
├── README.md
│
├── input/
│   └── weekly_2026_05_14/       ← drop supplier files here
│
├── output/
│   ├── reports/                 ← Excel output
│   ├── json/
│   │   └── failed/              ← raw LLM failures
│   └── logs/                    ← pipeline.log
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── logger.py
│   │
│   ├── extractors/
│   │   ├── __init__.py
│   │   ├── file_detector.py
│   │   ├── pdf_extractor.py
│   │   ├── image_extractor.py
│   │   └── excel_extractor.py
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── ollama_client.py
│   │   ├── prompts.py
│   │   └── qwen_normalizer.py
│   │
│   ├── validators/
│   │   ├── __init__.py
│   │   ├── json_validator.py
│   │   ├── unit_validator.py
│   │   └── duplicate_validator.py
│   │
│   ├── normalization/
│   │   ├── __init__.py
│   │   ├── product_normalizer.py
│   │   └── unit_converter.py
│   │
│   ├── analytics/
│   │   ├── __init__.py
│   │   └── cheapest_supplier.py
│   │
│   ├── exporters/
│   │   ├── __init__.py
│   │   └── excel_exporter.py
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py
│   │   ├── models.py
│   │   └── repository.py
│   │
│   └── services/
│       ├── __init__.py
│       ├── ingestion_service.py
│       ├── extraction_service.py
│       ├── normalization_service.py
│       └── reporting_service.py
│
└── sql/
    └── init.sql
```

---

## Environment Variables (`.env`)

```env
# Database
DB_HOST=postgres
DB_PORT=5432
DB_NAME=supplier_prices
DB_USER=admin
DB_PASSWORD=secret

# Ollama
OLLAMA_HOST=http://ollama:11434
OLLAMA_MODEL=qwen2.5:7b
OLLAMA_TIMEOUT=120

# Paths
INPUT_BASE_DIR=./input
OUTPUT_BASE_DIR=./output

# Logging
LOG_LEVEL=INFO
```

---

## Docker Compose (`docker-compose.yml`)

```yaml
version: "3.9"

services:
  app:
    build: .
    volumes:
      - ./input:/app/input
      - ./output:/app/output
    env_file:
      - .env
    depends_on:
      - postgres
      - ollama
    networks:
      - supplier-net

  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: supplier_prices
      POSTGRES_USER: admin
      POSTGRES_PASSWORD: secret
    volumes:
      - pg_data:/var/lib/postgresql/data
      - ./sql/init.sql:/docker-entrypoint-initdb.d/init.sql
    ports:
      - "5432:5432"
    networks:
      - supplier-net

  ollama:
    image: ollama/ollama:latest
    volumes:
      - ollama_data:/root/.ollama
    ports:
      - "11434:11434"
    networks:
      - supplier-net

volumes:
  pg_data:
  ollama_data:

networks:
  supplier-net:
```

> **Note:** If using Ollama already running on your Mac host (not in Docker), set `OLLAMA_HOST=http://host.docker.internal:11434` in `.env` and remove the ollama service from docker-compose.

---

## Dockerfile

```dockerfile
FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxrender1 \
    libxext6 \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY sql/ ./sql/

CMD ["python", "app/main.py"]
```

---

## requirements.txt

```
pandas==2.2.2
openpyxl==3.1.2
pdfplumber==0.11.0
pdf2image==1.17.0
paddleocr==2.7.3
paddlepaddle==2.6.1
SQLAlchemy==2.0.30
psycopg2-binary==2.9.9
pydantic==2.7.1
requests==2.32.2
python-dotenv==1.0.1
click==8.1.7
```

---

## First-Time Setup Commands

```bash
# 1. Clone / create project folder
cd /Users/haristhayyibu/POC/supplier-price-analyzer

# 2. Copy env file
cp .env.example .env

# 3. Create input/output folders
mkdir -p input/weekly_2026_05_14
mkdir -p output/reports output/json/failed output/logs

# 4. Drop sample supplier files into input folder
# (copy from instructions/sample-doc/)

# 5. Start services
docker compose up --build

# 6. In a separate terminal — process files
docker compose exec app python app/main.py process --input ./input/weekly_2026_05_14

# 7. Generate report
docker compose exec app python app/main.py report --date 2026-05-14
```

---

## Running Without Docker (host Python for development)

```bash
# Create virtual environment
python3.12 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set env (point DB to localhost, Ollama to localhost)
export DB_HOST=localhost
export OLLAMA_HOST=http://localhost:11434

# Run
python app/main.py process --input ./input/weekly_2026_05_14
```

> Requires PostgreSQL running locally and Ollama running (`ollama serve`)

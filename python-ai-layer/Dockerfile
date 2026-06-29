FROM python:3.11-slim

WORKDIR /app

# Install system deps for chromadb
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Ingest data into ChromaDB at container startup before serving
CMD ["sh", "-c", "python -m rag.ingest && uvicorn api.main:app --host 0.0.0.0 --port 8000"]

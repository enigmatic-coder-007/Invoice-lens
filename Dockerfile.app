FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    fastapi "uvicorn[standard]" python-multipart \
    sqlalchemy pydantic requests streamlit plotly pandas

COPY pipeline/ ./pipeline/
COPY api/ ./api/
COPY ui/ ./ui/

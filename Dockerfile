FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    apt-get update && apt-get install -y poppler-utils tesseract-ocr && \
    rm -rf /var/lib/apt/lists/*

COPY app ./app
COPY scripts ./scripts
COPY data ./data

ENV DATABASE_URL=postgresql+psycopg2://app:app@db:5432/app
ENV UPLOAD_DIR=/app/data/uploads
ENV IMAGE_DIR=/app/data/images

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

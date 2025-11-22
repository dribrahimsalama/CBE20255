# OCR ingestion and review workflow

This repository now includes a lightweight service for OCR'ing questions from PDFs, storing metadata, and moderating the results.

## Ingestion / OCR

Use `scripts/ingest_pdf.py` (or `python -m app.ocr`) to split PDFs into page images, optionally crop repeated regions, perform OCR with `pytesseract`, and emit JSON rows with `year`, `subject`, `topic`, `page`, `image_path`, and OCR `text`.

Example:

```bash
python scripts/ingest_pdf.py sample.pdf --year 2024 --subject "Physics" --topic "Optics" --crop-box 100,100,500,500 --json-output data/ingest.json
```

Images are saved to `data/images` by default and the JSON manifest can be posted to the API.

## Data model

`app/models.py` defines a `Question` table with indices on `year`, `subject`, `topic`, and a PostgreSQL `GIN` full-text index over OCR text. Each row records the source PDF, page number, OCR text, image path, and review status.

## API and UI

`app/main.py` exposes:
- `GET /api/questions` filters by `year`, `subject`, `topic`, or keyword search.
- `POST /api/admin/upload` and `PUT /api/admin/questions/{id}` for uploading PDFs and editing metadata/OCR text.
- Server-rendered pages for browsing questions, viewing individual items, and a moderation screen to edit/publish records.

## Deployment

`docker-compose.yml` starts a Postgres database and the FastAPI app (built via `Dockerfile`). OCR dependencies (`poppler-utils`, `tesseract-ocr`) are installed in the app image. Persist data by mounting the `data/` directory and the `pgdata` volume.

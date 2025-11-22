#!/usr/bin/env python
"""CLI wrapper for the OCR ingestion pipeline."""
from pathlib import Path
from app.ocr import ingest_pdf_cli


if __name__ == "__main__":
    ingest_pdf_cli()

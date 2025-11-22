import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from pdf2image import convert_from_path
from PIL import Image
import pytesseract


@dataclass
class OCRRecord:
    year: int
    subject: str
    topic: str
    page: int
    image_path: str
    text: str
    source_pdf: Optional[str] = None

    def to_dict(self) -> Dict:
        return {
            "year": self.year,
            "subject": self.subject,
            "topic": self.topic,
            "page": self.page,
            "image_path": self.image_path,
            "text": self.text,
            "source_pdf": self.source_pdf,
        }


def crop_regions(image: Image.Image, boxes: Optional[Sequence[Tuple[int, int, int, int]]]):
    if not boxes:
        return [image]
    return [image.crop(box) for box in boxes]


def ocr_image(image: Image.Image) -> str:
    return pytesseract.image_to_string(image)


def ingest_pdf_file(
    pdf_path: Path,
    output_dir: Path,
    year: int,
    subject: str,
    topic: str,
    crop_boxes: Optional[Sequence[Tuple[int, int, int, int]]] = None,
    image_format: str = "png",
    json_output: Optional[Path] = None,
) -> List[Dict]:
    output_dir.mkdir(parents=True, exist_ok=True)
    records: List[OCRRecord] = []
    pages = convert_from_path(str(pdf_path))

    for idx, page_image in enumerate(pages, start=1):
        regions = crop_regions(page_image, crop_boxes)
        for region_idx, region in enumerate(regions, start=1):
            filename = f"{pdf_path.stem}_p{idx}_q{region_idx}.{image_format}"
            image_path = output_dir / filename
            region.save(image_path)
            web_path = f"/images/{filename}"
            text = ocr_image(region)
            record = OCRRecord(
                year=year,
                subject=subject,
                topic=topic,
                page=idx,
                image_path=web_path,
                text=text,
                source_pdf=str(pdf_path),
            )
            records.append(record)

    if json_output:
        json_output.parent.mkdir(parents=True, exist_ok=True)
        with open(json_output, "w", encoding="utf-8") as f:
            json.dump([r.to_dict() for r in records], f, indent=2)

    return [r.to_dict() for r in records]


def ingest_pdf_cli():
    import argparse

    parser = argparse.ArgumentParser(description="OCR ingest pipeline")
    parser.add_argument("pdf", type=Path, help="Path to PDF to ingest")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--subject", required=True)
    parser.add_argument("--topic", required=True)
    parser.add_argument(
        "--output-dir", type=Path, default=Path("data/images"), help="Where to store images"
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=Path("data/ingest.json"),
        help="Where to store the JSON manifest",
    )
    parser.add_argument(
        "--crop-box",
        action="append",
        help="Optional crop box as x1,y1,x2,y2; repeat for multiple questions",
    )

    args = parser.parse_args()
    crop_boxes = None
    if args.crop_box:
        crop_boxes = []
        for box in args.crop_box:
            parts = [int(v) for v in box.split(",")]
            if len(parts) != 4:
                raise ValueError("Crop boxes must have four integers")
            crop_boxes.append(tuple(parts))

    records = ingest_pdf_file(
        pdf_path=args.pdf,
        output_dir=args.output_dir,
        year=args.year,
        subject=args.subject,
        topic=args.topic,
        crop_boxes=crop_boxes,
        json_output=args.json_output,
    )
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    ingest_pdf_cli()

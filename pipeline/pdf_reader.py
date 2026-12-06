from pathlib import Path
from typing import Any

import pdfplumber
from pdf2image import convert_from_path
from PIL import Image


def extract_pdf_content(
    pdf_path: str | Path,
    min_text_chars: int = 20,
    dpi: int = 300,
) -> dict[str, Any]:
    """Extract text from a digital PDF, or render pages to images for OCR.

    Args:
        pdf_path: Path to the input PDF file.
        min_text_chars: Minimum extracted characters across pages to treat
            the PDF as having selectable digital text.
        dpi: Resolution used when converting PDF pages into images.

    Returns:
        A dictionary containing:
        - "mode": "digital_text" or "ocr_images"
        - "text": Combined page text (empty string when mode is "ocr_images")
        - "pages_text": List of text per page (empty list in "ocr_images" mode)
        - "images": List of PIL Image objects (empty list in "digital_text" mode)
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")

    pages_text: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = (page.extract_text() or "").strip()
            pages_text.append(page_text)

    combined_text = "\n\n".join(text for text in pages_text if text).strip()

    if len(combined_text) >= min_text_chars:
        return {
            "mode": "digital_text",
            "text": combined_text,
            "pages_text": pages_text,
            "images": [],
        }

    images: list[Image.Image] = convert_from_path(str(path), dpi=dpi)
    return {
        "mode": "ocr_images",
        "text": "",
        "pages_text": [],
        "images": images,
    }# Sample edit to test GitHub commit label update

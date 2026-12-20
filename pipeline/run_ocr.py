import argparse
from pathlib import Path

from pipeline.ocr_engine import extract_text_from_image
from pipeline.pdf_reader import extract_pdf_content

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}


def extract_text(
    file_path: str | Path,
    preprocess: bool = True,
    lang: str = "eng",
    psm: int = 6,
) -> str:
    """Extract text from a PDF or image invoice file."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Invoice file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        result = extract_pdf_content(path)
        if result["mode"] == "digital_text":
            return result["text"]

        pages = [
            extract_text_from_image(img, preprocess=preprocess, lang=lang, psm=psm)
            for img in result["images"]
        ]
        return "\n\n".join(pages).strip()

    if suffix in IMAGE_EXTENSIONS:
        return extract_text_from_image(
            path, preprocess=preprocess, lang=lang, psm=psm
        )

    raise ValueError(f"Unsupported file type: {suffix}")


def main() -> None:
    """CLI entrypoint for extracting text from an invoice PDF or image."""
    parser = argparse.ArgumentParser(
        description="Extract text from a PDF or image invoice."
    )
    parser.add_argument("path", help="Path to the invoice PDF or image file")
    parser.add_argument(
        "--no-preprocess",
        action="store_true",
        help="Skip OpenCV image cleaning before OCR",
    )
    parser.add_argument("--lang", default="eng", help="Tesseract language code")
    parser.add_argument("--psm", type=int, default=6, help="Tesseract PSM mode")
    args = parser.parse_args()

    text = extract_text(
        args.path,
        preprocess=not args.no_preprocess,
        lang=args.lang,
        psm=args.psm,
    )
    print(text)


if __name__ == "__main__":
    main()

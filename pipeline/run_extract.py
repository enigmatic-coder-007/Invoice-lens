import argparse
from pathlib import Path

from pipeline.database import (
    DEFAULT_DB_URL,
    init_db,
    invoice_exists,
    save_invoice,
)
from pipeline.llm_extractor import DEFAULT_MODEL, extract_invoice_fields
from pipeline.ocr_engine import extract_text_from_image
from pipeline.pdf_reader import extract_pdf_content
from pipeline.run_ocr import IMAGE_EXTENSIONS
from pipeline.validator import apply_regex_fallbacks, validate_invoice


def read_invoice_text(file_path: Path) -> tuple[str, str]:
    """Return (text, extraction_mode) for a PDF or image invoice."""
    if not file_path.exists():
        raise FileNotFoundError(f"Invoice file not found: {file_path}")

    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        result = extract_pdf_content(file_path)
        if result["mode"] == "digital_text":
            return result["text"], "digital_text"

        pages = [extract_text_from_image(img) for img in result["images"]]
        return "\n\n".join(pages).strip(), "ocr_pdf"

    if suffix in IMAGE_EXTENSIONS:
        return extract_text_from_image(file_path), "ocr_image"

    raise ValueError(f"Unsupported file type: {suffix}")


def main() -> None:
    """Run extraction, regex fallbacks, validation rules, and SQLite save."""
    parser = argparse.ArgumentParser(
        description="Extract, validate, and save an invoice to SQLite."
    )
    parser.add_argument("path", help="Path to the invoice PDF or image file")
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Ollama model name (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--db-url",
        default=DEFAULT_DB_URL,
        help=f"SQLAlchemy database URL (default: {DEFAULT_DB_URL})",
    )
    args = parser.parse_args()

    file_path = Path(args.path)
    raw_text, mode = read_invoice_text(file_path)
    invoice, raw_llm_json = extract_invoice_fields(raw_text, model=args.model)
    invoice, fallbacks_used = apply_regex_fallbacks(invoice, raw_text)

    init_db(args.db_url)
    duplicate = invoice_exists(
        invoice.invoice_number, invoice.vendor_name, db_url=args.db_url
    )
    review_status, flags = validate_invoice(invoice, is_duplicate=duplicate)

    record = save_invoice(
        source_file=str(file_path),
        extraction_mode=mode,
        invoice=invoice,
        raw_text=raw_text,
        raw_llm_json=raw_llm_json,
        model_name=args.model,
        review_status=review_status,
        validation_flags=flags,
        regex_fallbacks=fallbacks_used,
        db_url=args.db_url,
    )

    print(f"Extraction mode: {mode}")
    print(f"Model: {args.model}")
    print(f"Regex fallbacks used: {fallbacks_used}")
    print(f"Validation flags: {flags}")
    print(invoice.model_dump_json(indent=2))
    print(
        f"\nSaved to SQLite -> row id={record.id}, status={record.review_status}"
    )


if __name__ == "__main__":
    main()

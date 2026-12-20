import argparse
from pathlib import Path

from pipeline.database import DEFAULT_DB_URL, init_db, save_invoice
from pipeline.llm_extractor import DEFAULT_MODEL, extract_invoice_fields
from pipeline.ocr_engine import extract_text_from_image
from pipeline.pdf_reader import extract_pdf_content
from pipeline.run_ocr import IMAGE_EXTENSIONS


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
    """Run the Phase 2 vertical slice: file -> text -> LLM -> Pydantic -> SQLite."""
    parser = argparse.ArgumentParser(
        description="Extract structured invoice fields and save them to SQLite."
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

    init_db(args.db_url)
    record = save_invoice(
        source_file=str(file_path),
        extraction_mode=mode,
        invoice=invoice,
        raw_text=raw_text,
        raw_llm_json=raw_llm_json,
        model_name=args.model,
        db_url=args.db_url,
    )

    print(f"Extraction mode: {mode}")
    print(f"Model: {args.model}")
    print(invoice.model_dump_json(indent=2))
    print(f"\nSaved to SQLite -> row id={record.id}, status={record.review_status}")


if __name__ == "__main__":
    main()

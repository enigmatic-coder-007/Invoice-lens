import json
import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from api.schemas import InvoiceOut, InvoiceReviewUpdate, InvoiceSummaryOut
from pipeline.database import (
    DEFAULT_DB_URL,
    InvoiceRecord,
    get_engine,
    init_db,
    invoice_exists,
    save_invoice,
)
from pipeline.llm_extractor import DEFAULT_MODEL, extract_invoice_fields
from pipeline.run_extract import read_invoice_text
from pipeline.validator import apply_regex_fallbacks, validate_invoice

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".tif",
    ".tiff",
    ".bmp",
    ".webp",
}


def _db_url() -> str:
    return os.getenv("DATABASE_URL", DEFAULT_DB_URL)


def _session_factory() -> sessionmaker[Session]:
    engine = get_engine(_db_url())
    return sessionmaker(bind=engine, expire_on_commit=False)


def _parse_json_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return [str(x) for x in data] if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def _to_invoice_out(record: InvoiceRecord) -> InvoiceOut:
    return InvoiceOut(
        id=record.id,
        source_file=record.source_file,
        extraction_mode=record.extraction_mode,
        vendor_name=record.vendor_name,
        invoice_number=record.invoice_number,
        order_number=record.order_number,
        invoice_date=record.invoice_date,
        due_date=record.due_date,
        currency=record.currency,
        subtotal=record.subtotal,
        tax_amount=record.tax_amount,
        total_amount=record.total_amount,
        tax_id=record.tax_id,
        model_name=record.model_name,
        review_status=record.review_status,
        validation_flags=_parse_json_list(
            getattr(record, "validation_flags", None)
        ),
        regex_fallbacks=_parse_json_list(
            getattr(record, "regex_fallbacks", None)
        ),
        created_at=record.created_at,
    )


app = FastAPI(title="Invoice Lens API", version="0.3.0")


@app.on_event("startup")
def on_startup() -> None:
    init_db(_db_url())


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "database_url": _db_url()}


@app.post("/invoices/upload", response_model=InvoiceOut, status_code=201)
async def upload_invoice(
    file: UploadFile = File(...),
    model: str = Query(default=DEFAULT_MODEL),
) -> InvoiceOut:
    filename = Path(file.filename or "upload.pdf").name
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400, detail=f"Unsupported file type: {suffix}"
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        raw_text, mode = read_invoice_text(tmp_path)
        invoice, raw_llm_json = extract_invoice_fields(raw_text, model=model)
        invoice, fallbacks_used = apply_regex_fallbacks(invoice, raw_text)

        db_url = _db_url()
        init_db(db_url)
        duplicate = invoice_exists(
            invoice.invoice_number, invoice.vendor_name, db_url=db_url
        )
        review_status, flags = validate_invoice(invoice, is_duplicate=duplicate)

        record = save_invoice(
            source_file=filename,
            extraction_mode=mode,
            invoice=invoice,
            raw_text=raw_text,
            raw_llm_json=raw_llm_json,
            model_name=model,
            review_status=review_status,
            validation_flags=flags,
            regex_fallbacks=fallbacks_used,
            db_url=db_url,
        )
        return _to_invoice_out(record)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    finally:
        tmp_path.unlink(missing_ok=True)


@app.get("/invoices", response_model=list[InvoiceOut])
def list_invoices(
    status: str | None = Query(default=None),
) -> list[InvoiceOut]:
    factory = _session_factory()
    with factory() as session:
        stmt = select(InvoiceRecord).order_by(InvoiceRecord.id.desc())
        if status:
            stmt = stmt.where(InvoiceRecord.review_status == status)
        rows = session.execute(stmt).scalars().all()
        return [_to_invoice_out(r) for r in rows]


@app.get("/invoices/{invoice_id}", response_model=InvoiceOut)
def get_invoice(invoice_id: int) -> InvoiceOut:
    factory = _session_factory()
    with factory() as session:
        record = session.get(InvoiceRecord, invoice_id)
        if not record:
            raise HTTPException(status_code=404, detail="Invoice not found")
        return _to_invoice_out(record)


@app.patch("/invoices/{invoice_id}/review", response_model=InvoiceOut)
def review_invoice(
    invoice_id: int, payload: InvoiceReviewUpdate
) -> InvoiceOut:
    factory = _session_factory()
    with factory() as session:
        record = session.get(InvoiceRecord, invoice_id)
        if not record:
            raise HTTPException(status_code=404, detail="Invoice not found")

        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(record, field, value)

        session.commit()
        session.refresh(record)
        return _to_invoice_out(record)


@app.get("/reports/summary", response_model=InvoiceSummaryOut)
def report_summary() -> InvoiceSummaryOut:
    factory = _session_factory()
    with factory() as session:
        total_invoices = session.scalar(
            select(func.count(InvoiceRecord.id))
        ) or 0
        approved_count = session.scalar(
            select(func.count(InvoiceRecord.id)).where(
                InvoiceRecord.review_status == "approved"
            )
        ) or 0
        needs_review_count = session.scalar(
            select(func.count(InvoiceRecord.id)).where(
                InvoiceRecord.review_status == "needs_review"
            )
        ) or 0
        pending_review_count = session.scalar(
            select(func.count(InvoiceRecord.id)).where(
                InvoiceRecord.review_status == "pending_review"
            )
        ) or 0
        total_spend = float(
            session.scalar(select(func.coalesce(func.sum(InvoiceRecord.total_amount), 0.0)))
            or 0.0
        )
        total_tax = float(
            session.scalar(select(func.coalesce(func.sum(InvoiceRecord.tax_amount), 0.0)))
            or 0.0
        )

        return InvoiceSummaryOut(
            total_invoices=total_invoices,
            approved_count=approved_count,
            needs_review_count=needs_review_count,
            pending_review_count=pending_review_count,
            total_spend=total_spend,
            total_tax=total_tax,
        )

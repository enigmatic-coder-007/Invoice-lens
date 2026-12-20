import json
import os
from datetime import UTC, datetime

from sqlalchemy import DateTime, Float, String, Text, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from pipeline.schemas import ExtractedInvoice

DEFAULT_DB_URL = os.getenv("DATABASE_URL", "sqlite:///invoice_lens.db")


class Base(DeclarativeBase):
    """Base class for SQLAlchemy ORM models."""


class InvoiceRecord(Base):
    """Persisted invoice record stored in SQLite."""

    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source_file: Mapped[str] = mapped_column(String(255))
    extraction_mode: Mapped[str] = mapped_column(String(32))
    vendor_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    invoice_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    order_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    invoice_date: Mapped[str | None] = mapped_column(String(50), nullable=True)
    due_date: Mapped[str | None] = mapped_column(String(50), nullable=True)
    currency: Mapped[str | None] = mapped_column(String(16), nullable=True)
    subtotal: Mapped[float | None] = mapped_column(Float, nullable=True)
    tax_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    tax_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    raw_text: Mapped[str] = mapped_column(Text)
    raw_llm_json: Mapped[str] = mapped_column(Text)
    regex_fallbacks: Mapped[str] = mapped_column(Text, default="[]")
    validation_flags: Mapped[str] = mapped_column(Text, default="[]")
    model_name: Mapped[str] = mapped_column(String(100))
    review_status: Mapped[str] = mapped_column(
        String(32), default="pending_review"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


def get_engine(db_url: str = DEFAULT_DB_URL):
    """Create a SQLAlchemy engine for the configured database URL."""
    connect_args = (
        {"check_same_thread": False} if db_url.startswith("sqlite") else {}
    )
    return create_engine(db_url, connect_args=connect_args)


def init_db(db_url: str = DEFAULT_DB_URL) -> None:
    """Create database tables if they do not already exist."""
    engine = get_engine(db_url)
    Base.metadata.create_all(engine)


def invoice_exists(
    invoice_number: str | None,
    vendor_name: str | None,
    db_url: str = DEFAULT_DB_URL,
) -> bool:
    """Return True if an invoice with matching vendor and number is saved."""
    if not invoice_number or not vendor_name:
        return False
    engine = get_engine(db_url)
    session_factory = sessionmaker(bind=engine)
    with session_factory() as session:
        existing = session.scalar(
            select(InvoiceRecord.id)
            .where(
                func.lower(InvoiceRecord.invoice_number)
                == invoice_number.strip().lower(),
                func.lower(InvoiceRecord.vendor_name)
                == vendor_name.strip().lower(),
            )
            .limit(1)
        )
        return existing is not None


def save_invoice(
    source_file: str,
    extraction_mode: str,
    invoice: ExtractedInvoice,
    raw_text: str,
    raw_llm_json: str,
    model_name: str,
    review_status: str = "pending_review",
    validation_flags: list[str] | None = None,
    regex_fallbacks: list[str] | None = None,
    db_url: str = DEFAULT_DB_URL,
) -> InvoiceRecord:
    """Insert an extracted invoice record into SQLite and return it."""
    engine = get_engine(db_url)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    record = InvoiceRecord(
        source_file=source_file,
        extraction_mode=extraction_mode,
        vendor_name=invoice.vendor_name,
        invoice_number=invoice.invoice_number,
        order_number=invoice.order_number,
        invoice_date=invoice.invoice_date,
        due_date=invoice.due_date,
        currency=invoice.currency,
        subtotal=invoice.subtotal,
        tax_amount=invoice.tax_amount,
        total_amount=invoice.total_amount,
        tax_id=invoice.tax_id,
        raw_text=raw_text,
        raw_llm_json=raw_llm_json,
        regex_fallbacks=json.dumps(regex_fallbacks or []),
        validation_flags=json.dumps(validation_flags or []),
        model_name=model_name,
        review_status=review_status,
    )

    with session_factory() as session:
        session.add(record)
        session.commit()
        return record

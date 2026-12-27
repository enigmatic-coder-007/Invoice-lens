from datetime import datetime

from pydantic import BaseModel, Field


class InvoiceReviewUpdate(BaseModel):
    """Payload for human-in-the-loop review edits."""

    vendor_name: str | None = None
    invoice_number: str | None = None
    order_number: str | None = None
    invoice_date: str | None = None
    due_date: str | None = None
    currency: str | None = None
    subtotal: float | None = None
    tax_amount: float | None = None
    total_amount: float | None = None
    tax_id: str | None = None
    review_status: str = Field(
        default="approved",
        pattern="^(pending_review|needs_review|approved|rejected)$",
    )


class InvoiceOut(BaseModel):
    """Serialized invoice record returned by the API."""

    id: int
    source_file: str
    extraction_mode: str
    vendor_name: str | None = None
    invoice_number: str | None = None
    order_number: str | None = None
    invoice_date: str | None = None
    due_date: str | None = None
    currency: str | None = None
    subtotal: float | None = None
    tax_amount: float | None = None
    total_amount: float | None = None
    tax_id: str | None = None
    model_name: str
    review_status: str
    validation_flags: list[str] = Field(default_factory=list)
    regex_fallbacks: list[str] = Field(default_factory=list)
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class InvoiceSummaryOut(BaseModel):
    """Aggregated metrics for the Streamlit dashboard."""

    total_invoices: int
    approved_count: int
    needs_review_count: int
    pending_review_count: int
    total_spend: float
    total_tax: float

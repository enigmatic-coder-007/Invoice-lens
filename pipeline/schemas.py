from pydantic import BaseModel, Field

# comment
class ExtractedInvoice(BaseModel):
    """Structured invoice fields extracted by the local LLM."""

    vendor_name: str | None = Field(default=None, description="Supplier name")
    invoice_number: str | None = Field(default=None, description="Invoice number")
    order_number: str | None = Field(default=None, description="Order or PO #")
    invoice_date: str | None = Field(
        default=None, description="Invoice date (prefer YYYY-MM-DD)"
    )
    due_date: str | None = Field(
        default=None, description="Payment due date (prefer YYYY-MM-DD)"
    )
    currency: str | None = Field(default=None, description="Currency code")
    subtotal: float | None = Field(default=None, description="Amount before tax")
    tax_amount: float | None = Field(default=None, description="Tax amount")
    total_amount: float | None = Field(default=None, description="Total due")
    tax_id: str | None = Field(
        default=None, description="Vendor tax ID (e.g. GSTIN, VAT, ABN)"
    )

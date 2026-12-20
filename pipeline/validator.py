import re
from datetime import date, datetime

from pipeline.schemas import ExtractedInvoice

GSTIN_PATTERN = re.compile(
    r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b"
)
INVOICE_NUMBER_PATTERN = re.compile(
    r"(?i)invoice\s*(?:number|no\.?|#)\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-/]*)"
)
ORDER_NUMBER_PATTERN = re.compile(
    r"(?i)(?:order|po)\s*(?:number|no\.?|#)\s*[:\-]?\s*([A-Z0-9][A-Z0-9\-/]*)"
)
CURRENCY_AMOUNT = (
    r"(?:INR|USD|EUR|GBP|AUD|Rs\.?|[₹$€£])?\s*([\d,]+\.\d{2})(?!\s*%)"
)
SUBTOTAL_PATTERN = re.compile(
    rf"(?i)sub\s*total\s*[:\-]?\s*{CURRENCY_AMOUNT}"
)
TAX_PATTERN = re.compile(
    rf"(?i)\b(?:tax(?:\s+amount)?|gst|cgst|sgst|igst|vat)"
    rf"(?:\s*\([^)]*\)|\s+\d+(?:\.\d+)?%?)?\s*[:\-]?\s*{CURRENCY_AMOUNT}"
)
TOTAL_PATTERN = re.compile(
    rf"(?i)\b(?:grand\s+total|total\s+due|amount\s+due|total)\b"
    rf"\s*[:\-]?\s*{CURRENCY_AMOUNT}"
)
DATE_VALUE = (
    r"(\d{4}-\d{2}-\d{2}|\d{1,2}[/\-]\d{1,2}[/\-]\d{4}|"
    r"[A-Za-z]+\s+\d{1,2},\s*\d{4}|\d{1,2}\s+[A-Za-z]+\s+\d{4})"
)
INVOICE_DATE_PATTERN = re.compile(
    rf"(?i)invoice\s+date\s*[:\-]?\s*{DATE_VALUE}"
)
DUE_DATE_PATTERN = re.compile(rf"(?i)due\s+date\s*[:\-]?\s*{DATE_VALUE}")

DATE_FORMATS = (
    "%Y-%m-%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%Y/%m/%d",
    "%B %d, %Y",
    "%b %d, %Y",
    "%d %B %Y",
    "%d %b %Y",
)


def _to_float(raw_value: str) -> float:
    return float(raw_value.replace(",", "").strip())


def _extract_total_fallback(raw_text: str) -> float | None:
    for match in TOTAL_PATTERN.finditer(raw_text):
        prefix = raw_text[max(0, match.start() - 5) : match.start()].lower()
        if prefix.endswith(("sub", "sub ")):
            continue
        return _to_float(match.group(1))
    return None


def _detect_currency(raw_text: str) -> str | None:
    if "₹" in raw_text or re.search(r"\b(INR|Rs\.?)\b", raw_text):
        return "INR"
    if "€" in raw_text or re.search(r"\bEUR\b", raw_text):
        return "EUR"
    if "£" in raw_text or re.search(r"\bGBP\b", raw_text):
        return "GBP"
    if re.search(r"\bAUD\b", raw_text):
        return "AUD"
    if "$" in raw_text or re.search(r"\bUSD\b", raw_text):
        return "USD"
    return None


def parse_invoice_date(value: str | None) -> date | None:
    """Parse common invoice date formats into a date object."""
    if not value:
        return None
    cleaned = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return None


def apply_regex_fallbacks(
    invoice: ExtractedInvoice,
    raw_text: str,
) -> tuple[ExtractedInvoice, list[str]]:
    """Fill missing fields using deterministic regex matches from raw text."""
    updates: dict[str, object] = {}
    fallbacks_used: list[str] = []

    if not invoice.invoice_number:
        match = INVOICE_NUMBER_PATTERN.search(raw_text)
        if match:
            updates["invoice_number"] = match.group(1).strip()
            fallbacks_used.append("invoice_number")

    if not invoice.order_number:
        match = ORDER_NUMBER_PATTERN.search(raw_text)
        if match:
            updates["order_number"] = match.group(1).strip()
            fallbacks_used.append("order_number")

    if not invoice.invoice_date:
        match = INVOICE_DATE_PATTERN.search(raw_text)
        if match:
            parsed = parse_invoice_date(match.group(1))
            updates["invoice_date"] = (
                parsed.isoformat() if parsed else match.group(1).strip()
            )
            fallbacks_used.append("invoice_date")

    if not invoice.due_date:
        match = DUE_DATE_PATTERN.search(raw_text)
        if match:
            parsed = parse_invoice_date(match.group(1))
            updates["due_date"] = (
                parsed.isoformat() if parsed else match.group(1).strip()
            )
            fallbacks_used.append("due_date")

    if not invoice.tax_id or not GSTIN_PATTERN.fullmatch(
        invoice.tax_id.strip().upper()
    ):
        match = GSTIN_PATTERN.search(raw_text.upper())
        if match:
            updates["tax_id"] = match.group(0)
            fallbacks_used.append("tax_id")

    if invoice.subtotal is None:
        match = SUBTOTAL_PATTERN.search(raw_text)
        if match:
            updates["subtotal"] = _to_float(match.group(1))
            fallbacks_used.append("subtotal")

    if invoice.tax_amount is None:
        match = TAX_PATTERN.search(raw_text)
        if match:
            updates["tax_amount"] = _to_float(match.group(1))
            fallbacks_used.append("tax_amount")

    if invoice.total_amount is None:
        amount = _extract_total_fallback(raw_text)
        if amount is not None:
            updates["total_amount"] = amount
            fallbacks_used.append("total_amount")

    if not invoice.currency:
        currency = _detect_currency(raw_text)
        if currency:
            updates["currency"] = currency
            fallbacks_used.append("currency")

    return invoice.model_copy(update=updates), fallbacks_used


def validate_invoice(
    invoice: ExtractedInvoice,
    is_duplicate: bool = False,
    math_tolerance: float = 0.05,
) -> tuple[str, list[str]]:
    """Run deterministic business rules and return (review_status, flags)."""
    flags: list[str] = []

    required = ("vendor_name", "invoice_number", "invoice_date", "total_amount")
    for field in required:
        value = getattr(invoice, field)
        if value is None or (isinstance(value, str) and not value.strip()):
            flags.append(f"missing_{field}")

    if invoice.tax_id:
        normalized_tax_id = invoice.tax_id.strip().upper()
        if not GSTIN_PATTERN.fullmatch(normalized_tax_id):
            flags.append("invalid_gstin_format")

    inv_date = parse_invoice_date(invoice.invoice_date)
    due_date = parse_invoice_date(invoice.due_date)
    if invoice.invoice_date and inv_date is None:
        flags.append("invalid_invoice_date")
    if invoice.due_date and due_date is None:
        flags.append("invalid_due_date")
    if inv_date and due_date and due_date < inv_date:
        flags.append("due_date_before_invoice_date")

    if (
        invoice.subtotal is not None
        and invoice.tax_amount is not None
        and invoice.total_amount is not None
    ):
        expected_total = invoice.subtotal + invoice.tax_amount
        if abs(expected_total - invoice.total_amount) > math_tolerance:
            flags.append(
                f"total_mismatch:{expected_total:.2f}!={invoice.total_amount:.2f}"
            )
    elif (
        invoice.subtotal is not None
        and invoice.total_amount is not None
        and abs(invoice.subtotal - invoice.total_amount) > math_tolerance
    ):
        flags.append("missing_tax_amount")

    if is_duplicate:
        flags.append("duplicate_invoice")

    status = "needs_review" if flags else "approved"
    return status, flags

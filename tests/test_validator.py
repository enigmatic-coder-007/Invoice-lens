from pipeline.schemas import ExtractedInvoice
from pipeline.validator import apply_regex_fallbacks, validate_invoice


def test_approved_invoice_passes():
    inv = ExtractedInvoice(
        vendor_name="Acme Supplies",
        invoice_number="INV-101",
        invoice_date="2026-12-01",
        due_date="2026-12-15",
        currency="INR",
        subtotal=1000.0,
        tax_amount=180.0,
        total_amount=1180.0,
        tax_id="27AABCU9603R1ZM",
    )
    status, flags = validate_invoice(inv)
    assert status == "approved"
    assert flags == []


def test_total_mismatch_flagged():
    inv = ExtractedInvoice(
        vendor_name="Acme Supplies",
        invoice_number="INV-102",
        invoice_date="2026-12-01",
        subtotal=1000.0,
        tax_amount=180.0,
        total_amount=1500.0,
    )
    status, flags = validate_invoice(inv)
    assert status == "needs_review"
    assert any(f.startswith("total_mismatch:") for f in flags)


def test_due_date_before_invoice_date_and_duplicate():
    inv = ExtractedInvoice(
        vendor_name="Acme Supplies",
        invoice_number="INV-103",
        invoice_date="2026-12-20",
        due_date="2026-12-10",
        total_amount=500.0,
    )
    status, flags = validate_invoice(inv, is_duplicate=True)
    assert status == "needs_review"
    assert "due_date_before_invoice_date" in flags
    assert "duplicate_invoice" in flags


def test_regex_fallback_recovers_gstin_and_total():
    inv = ExtractedInvoice(vendor_name="Test Corp", invoice_date="2026-12-01")
    raw_text = "Invoice No: INV-999\nGSTIN: 27AABCU9603R1ZM\nTotal: INR 250.00"
    updated, used = apply_regex_fallbacks(inv, raw_text)
    assert updated.invoice_number == "INV-999"
    assert updated.tax_id == "27AABCU9603R1ZM"
    assert updated.total_amount == 250.0
    assert "invoice_number" in used

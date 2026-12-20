"""Generate synthetic invoice PDFs and a ground_truth.json manifest."""

import argparse
import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

INVOICE_SPECS: list[dict[str, object]] = [
    {
        "filename": "01_clean_standard.pdf",
        "vendor_name": "Vertex Cloud Solutions Pvt Ltd",
        "vendor_address": "42 MG Road, Bengaluru 560001",
        "customer_name": "Acme Analytics India",
        "invoice_number": "SYN-2026-001",
        "order_number": "PO-9001",
        "invoice_date": "2026-12-01",
        "due_date": "2026-12-31",
        "tax_id": "27AABCU9603R1ZM",
        "currency": "INR",
        "items": [
            ("Cloud Hosting (Monthly)", 1, 1000.00),
            ("API Support Retainer", 2, 250.00),
        ],
        "subtotal": 1500.00,
        "tax_label": "GST 18%",
        "tax_amount": 270.00,
        "total_amount": 1770.00,
        "expected_status": "approved",
        "expected_flags": [],
    },
    {
        "filename": "02_clean_usd_export.pdf",
        "vendor_name": "Northwind Design Studio",
        "vendor_address": "800 Market Street, Austin TX 78701",
        "customer_name": "Acme Analytics India",
        "invoice_number": "SYN-2026-002",
        "order_number": "PO-9002",
        "invoice_date": "2026-12-05",
        "due_date": "2026-12-20",
        "tax_id": None,
        "currency": "USD",
        "items": [("UI Wireframes Package", 4, 125.00)],
        "subtotal": 500.00,
        "tax_label": "Tax 10%",
        "tax_amount": 50.00,
        "total_amount": 550.00,
        "expected_status": "approved",
        "expected_flags": [],
    },
    {
        "filename": "03_bad_total_math.pdf",
        "vendor_name": "Apex Logistics LLP",
        "vendor_address": "14 Industrial Estate, Pune 411018",
        "customer_name": "Acme Analytics India",
        "invoice_number": "SYN-2026-003",
        "order_number": "PO-9003",
        "invoice_date": "2026-12-08",
        "due_date": "2026-12-22",
        "tax_id": "07AAECA1234F1Z5",
        "currency": "INR",
        "items": [("Freight Shipping", 1, 2000.00)],
        "subtotal": 2000.00,
        "tax_label": "GST 18%",
        "tax_amount": 360.00,
        "total_amount": 2500.00,
        "expected_status": "needs_review",
        "expected_flags": ["total_mismatch:2360.00!=2500.00"],
    },
    {
        "filename": "04_invalid_gstin.pdf",
        "vendor_name": "Brightline Hardware Corp",
        "vendor_address": "9 Nehru Place, New Delhi 110019",
        "customer_name": "Acme Analytics India",
        "invoice_number": "SYN-2026-004",
        "order_number": "PO-9004",
        "invoice_date": "2026-12-10",
        "due_date": "2026-12-25",
        "tax_id": "27AABCU9603R1XM",
        "currency": "INR",
        "items": [("USB-C Docking Stations", 5, 400.00)],
        "subtotal": 2000.00,
        "tax_label": "GST 18%",
        "tax_amount": 360.00,
        "total_amount": 2360.00,
        "expected_status": "needs_review",
        "expected_flags": ["invalid_gstin_format"],
    },
    {
        "filename": "05_due_before_invoice_date.pdf",
        "vendor_name": "Metro Office Supplies",
        "vendor_address": "77 Park Street, Kolkata 700016",
        "customer_name": "Acme Analytics India",
        "invoice_number": "SYN-2026-005",
        "order_number": "PO-9005",
        "invoice_date": "2026-12-18",
        "due_date": "2026-12-10",
        "tax_id": "29ABCDE1234F1Z2",
        "currency": "INR",
        "items": [("A4 Paper Reams", 10, 150.00)],
        "subtotal": 1500.00,
        "tax_label": "GST 12%",
        "tax_amount": 180.00,
        "total_amount": 1680.00,
        "expected_status": "needs_review",
        "expected_flags": ["due_date_before_invoice_date"],
    },
    {
        "filename": "06_missing_invoice_number.pdf",
        "vendor_name": "Orbit Catering Services",
        "vendor_address": "22 Linking Road, Mumbai 400050",
        "customer_name": "Acme Analytics India",
        "invoice_number": None,
        "order_number": "PO-9006",
        "invoice_date": "2026-12-12",
        "due_date": "2026-12-26",
        "tax_id": "27AAACO1234M1Z8",
        "currency": "INR",
        "items": [("Team Lunch Buffet", 1, 3000.00)],
        "subtotal": 3000.00,
        "tax_label": "GST 5%",
        "tax_amount": 150.00,
        "total_amount": 3150.00,
        "expected_status": "needs_review",
        "expected_flags": ["missing_invoice_number"],
    },
    {
        "filename": "07_duplicate_of_01.pdf",
        "vendor_name": "Vertex Cloud Solutions Pvt Ltd",
        "vendor_address": "42 MG Road, Bengaluru 560001",
        "customer_name": "Acme Analytics India",
        "invoice_number": "SYN-2026-001",
        "order_number": "PO-9001",
        "invoice_date": "2026-12-01",
        "due_date": "2026-12-31",
        "tax_id": "27AABCU9603R1ZM",
        "currency": "INR",
        "items": [
            ("Cloud Hosting (Monthly)", 1, 1000.00),
            ("API Support Retainer", 2, 250.00),
        ],
        "subtotal": 1500.00,
        "tax_label": "GST 18%",
        "tax_amount": 270.00,
        "total_amount": 1770.00,
        "expected_status": "needs_review",
        "expected_flags": ["duplicate_invoice"],
    },
]


def render_invoice_pdf(spec: dict[str, object], output_path: Path) -> None:
    """Render a single synthetic invoice specification as an A4 PDF."""
    c = canvas.Canvas(str(output_path), pagesize=A4)
    width, height = A4
    margin = 50
    y = height - 60

    c.setFont("Helvetica-Bold", 20)
    c.drawString(margin, y, "TAX INVOICE")
    y -= 30

    c.setFont("Helvetica-Bold", 12)
    c.drawString(margin, y, f"From: {spec['vendor_name']}")
    y -= 16
    c.setFont("Helvetica", 10)
    c.drawString(margin, y, str(spec["vendor_address"]))
    y -= 16
    if spec["tax_id"]:
        c.drawString(margin, y, f"GSTIN: {spec['tax_id']}")
        y -= 16

    y -= 12
    c.setFont("Helvetica", 11)
    c.drawString(margin, y, f"Bill To: {spec['customer_name']}")
    y -= 24

    if spec["invoice_number"]:
        c.drawString(margin, y, f"Invoice Number: {spec['invoice_number']}")
        y -= 16
    c.drawString(margin, y, f"Order Number: {spec['order_number']}")
    y -= 16
    c.drawString(margin, y, f"Invoice Date: {spec['invoice_date']}")
    y -= 16
    c.drawString(margin, y, f"Due Date: {spec['due_date']}")
    y -= 28

    c.setFont("Helvetica-Bold", 11)
    c.drawString(margin, y, "Description")
    c.drawRightString(width - 200, y, "Qty")
    c.drawRightString(width - 125, y, "Rate")
    c.drawRightString(width - margin, y, "Amount")
    y -= 6
    c.line(margin, y, width - margin, y)
    y -= 18

    currency = str(spec["currency"])
    c.setFont("Helvetica", 10)
    for description, qty, rate in spec["items"]:  # type: ignore[union-attr]
        line_total = qty * rate
        c.drawString(margin, y, str(description))
        c.drawRightString(width - 200, y, str(qty))
        c.drawRightString(width - 125, y, f"{currency} {rate:,.2f}")
        c.drawRightString(width - margin, y, f"{currency} {line_total:,.2f}")
        y -= 18

    y -= 10
    c.line(margin, y, width - margin, y)
    y -= 20

    totals = [
        ("Subtotal", float(spec["subtotal"])),
        (f"Tax Amount ({spec['tax_label']})", float(spec["tax_amount"])),
        ("Total Due", float(spec["total_amount"])),
    ]
    for idx, (label, amount) in enumerate(totals):
        c.setFont("Helvetica-Bold" if idx == 2 else "Helvetica", 11)
        c.drawString(width - 260, y, f"{label}:")
        c.drawRightString(width - margin, y, f"{currency} {amount:,.2f}")
        y -= 18

    c.save()


def generate_dataset(output_dir: Path) -> Path:
    """Create all synthetic PDFs and write ground_truth.json."""
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest: list[dict[str, object]] = []

    for spec in INVOICE_SPECS:
        pdf_path = output_dir / str(spec["filename"])
        render_invoice_pdf(spec, pdf_path)
        manifest.append(
            {
                "filename": spec["filename"],
                "vendor_name": spec["vendor_name"],
                "invoice_number": spec["invoice_number"],
                "order_number": spec["order_number"],
                "invoice_date": spec["invoice_date"],
                "due_date": spec["due_date"],
                "tax_id": spec["tax_id"],
                "currency": spec["currency"],
                "subtotal": spec["subtotal"],
                "tax_amount": spec["tax_amount"],
                "total_amount": spec["total_amount"],
                "expected_status": spec["expected_status"],
                "expected_flags": spec["expected_flags"],
            }
        )

    manifest_path = output_dir / "ground_truth.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest_path


def main() -> None:
    """CLI entrypoint to generate synthetic test invoices."""
    parser = argparse.ArgumentParser(
        description="Generate synthetic invoice PDFs for testing."
    )
    parser.add_argument(
        "--output-dir",
        default="synthetic_invoices",
        help="Directory to write generated PDFs and ground_truth.json",
    )
    args = parser.parse_args()

    manifest_path = generate_dataset(Path(args.output_dir))
    print(f"Generated {len(INVOICE_SPECS)} PDFs in {manifest_path.parent}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()

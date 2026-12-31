import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

OUT_DIR = Path("synthetic_invoices_25")

INVOICES = [
    # 1-5: Clean INR standard & Sleek Bill-style rich layouts
    {
        "filename": "01_clean_inr_saas.pdf",
        "vendor_name": "Vertex Cloud Solutions Pvt Ltd",
        "vendor_gstin": "27AABCV1234F1Z5",
        "buyer_name": "Northstar Retail LLP",
        "buyer_gstin": "07AAACN5678K1Z2",
        "invoice_number": "SYN-2026-001",
        "order_number": "PO-9001",
        "invoice_date": "2026-12-01",
        "due_date": "2026-12-31",
        "currency": "INR",
        "subtotal": 1500.00,
        "tax_amount": 270.00,
        "total_amount": 1770.00,
        "expected_status": "approved",
        "expected_flags": [],
        "extra": {"po_date": "2026-11-20", "shipping": 0.0, "discount": 0.0},
    },
    {
        "filename": "02_clean_usd_export.pdf",
        "vendor_name": "Cobalt Analytics Inc",
        "vendor_gstin": None,
        "buyer_name": "Orion Tech Pvt Ltd",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-002",
        "order_number": "PO-9002",
        "invoice_date": "2026-12-02",
        "due_date": "2027-01-01",
        "currency": "USD",
        "subtotal": 1200.00,
        "tax_amount": 0.00,
        "total_amount": 1200.00,
        "expected_status": "approved",
        "expected_flags": [],
        "extra": {"note": "Zero-rated export service"},
    },
    {
        "filename": "03_sleek_style_dual_gstin.pdf",
        "vendor_name": "Sorina Industrial Supplies",
        "vendor_gstin": "33AABCS1234A1Z9",
        "buyer_name": "Ab Company",
        "buyer_gstin": "09AAMFC0376K1Z4",
        "invoice_number": "INV-X33",
        "order_number": "PO-02",
        "invoice_date": "2026-11-21",
        "due_date": "2026-12-03",
        "currency": "INR",
        "subtotal": 25700.00,
        "tax_amount": 3454.90,
        "total_amount": 29154.90,
        "expected_status": "approved",
        "expected_flags": [],
        "extra": {
            "po_date": "2026-11-10",
            "waybill": "234",
            "lr_no": "B256",
            "delivery_note": "05",
            "vehicle_no": "B 230 BLR",
        },
    },
    {
        "filename": "04_sleek_style_shipping_roundoff.pdf",
        "vendor_name": "Deccan Chemicals Pvt Ltd",
        "vendor_gstin": "29AABCD9012M1Z3",
        "buyer_name": "Kaveri Foods",
        "buyer_gstin": "27AAACK3321P1Z7",
        "invoice_number": "SYN-2026-004",
        "order_number": "PO-9004",
        "invoice_date": "2026-12-03",
        "due_date": "2026-12-18",
        "currency": "INR",
        "subtotal": 10000.00,
        "tax_amount": 1800.00,
        "total_amount": 11800.00,
        "expected_status": "approved",
        "expected_flags": [],
        "extra": {"shipping": 250.0, "discount": 250.0, "round_off": 0.0},
    },
    {
        "filename": "05_clean_inr_consulting.pdf",
        "vendor_name": "Meridian Advisory LLP",
        "vendor_gstin": "07AABCM4455R1Z1",
        "buyer_name": "Prism Ventures",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-005",
        "order_number": "PO-9005",
        "invoice_date": "2026-12-04",
        "due_date": "2026-12-19",
        "currency": "INR",
        "subtotal": 45000.00,
        "tax_amount": 8100.00,
        "total_amount": 53100.00,
        "expected_status": "approved",
        "expected_flags": [],
        "extra": {},
    },
    # 6-9: Bad total math
    {
        "filename": "06_bad_total_math_small.pdf",
        "vendor_name": "Apex Logistics LLP",
        "vendor_gstin": "27AABCA9988K1Z4",
        "buyer_name": "Global Mart",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-006",
        "order_number": "PO-9006",
        "invoice_date": "2026-12-05",
        "due_date": "2026-12-20",
        "currency": "INR",
        "subtotal": 2000.00,
        "tax_amount": 360.00,
        "total_amount": 2500.00,
        "expected_status": "needs_review",
        "expected_flags": ["total_mismatch:2360.00!=2500.00"],
        "extra": {},
    },
    {
        "filename": "07_bad_total_math_large.pdf",
        "vendor_name": "Horizon Freight Pvt Ltd",
        "vendor_gstin": "24AABCH7711L1Z8",
        "buyer_name": "Solaris Mfg",
        "buyer_gstin": "24AAACS1122E1Z6",
        "invoice_number": "SYN-2026-007",
        "order_number": "PO-9007",
        "invoice_date": "2026-12-06",
        "due_date": "2026-12-21",
        "currency": "INR",
        "subtotal": 12500.00,
        "tax_amount": 2250.00,
        "total_amount": 15999.00,
        "expected_status": "needs_review",
        "expected_flags": ["total_mismatch:14750.00!=15999.00"],
        "extra": {},
    },
    {
        "filename": "08_bad_total_math_understated.pdf",
        "vendor_name": "Prime Hardware Co",
        "vendor_gstin": "06AABCP3344D1Z2",
        "buyer_name": "BuildRight India",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-008",
        "order_number": "PO-9008",
        "invoice_date": "2026-12-07",
        "due_date": "2026-12-22",
        "currency": "INR",
        "subtotal": 8000.00,
        "tax_amount": 960.00,
        "total_amount": 8000.00,
        "expected_status": "needs_review",
        "expected_flags": ["total_mismatch:8960.00!=8000.00"],
        "extra": {},
    },
    {
        "filename": "09_bad_total_math_usd.pdf",
        "vendor_name": "BluePeak Hosting LLC",
        "vendor_gstin": None,
        "buyer_name": "Vanguard Apps",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-009",
        "order_number": "PO-9009",
        "invoice_date": "2026-12-08",
        "due_date": "2027-01-07",
        "currency": "USD",
        "subtotal": 500.00,
        "tax_amount": 50.00,
        "total_amount": 599.00,
        "expected_status": "needs_review",
        "expected_flags": ["total_mismatch:550.00!=599.00"],
        "extra": {},
    },
    # 10-12: Invalid GSTIN format
    {
        "filename": "10_invalid_gstin_short.pdf",
        "vendor_name": "Metro Print Works",
        "vendor_gstin": "27ABCDE123",
        "buyer_name": "City Books",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-010",
        "order_number": "PO-9010",
        "invoice_date": "2026-12-09",
        "due_date": "2026-12-24",
        "currency": "INR",
        "subtotal": 3200.00,
        "tax_amount": 576.00,
        "total_amount": 3776.00,
        "expected_status": "needs_review",
        "expected_flags": ["invalid_gstin_format"],
        "extra": {},
    },
    {
        "filename": "11_invalid_gstin_sleek_dummy.pdf",
        "vendor_name": "Sorina TEST 123",
        "vendor_gstin": "123456711111111",
        "buyer_name": "Ab Company",
        "buyer_gstin": "09AAMFC0376K1Z4",
        "invoice_number": "SYN-2026-011",
        "order_number": "PO-9011",
        "invoice_date": "2026-12-10",
        "due_date": "2026-12-25",
        "currency": "INR",
        "subtotal": 24000.00,
        "tax_amount": 3425.00,
        "total_amount": 27425.00,
        "expected_status": "needs_review",
        "expected_flags": ["invalid_gstin_format"],
        "extra": {"note": "Matches dummy vendor GSTIN format from sample"},
    },
    {
        "filename": "12_invalid_gstin_bad_chars.pdf",
        "vendor_name": "Zenith Packaging",
        "vendor_gstin": "27AABZ99999$$Z5",
        "buyer_name": "FreshBox Pvt Ltd",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-012",
        "order_number": "PO-9012",
        "invoice_date": "2026-12-11",
        "due_date": "2026-12-26",
        "currency": "INR",
        "subtotal": 4500.00,
        "tax_amount": 540.00,
        "total_amount": 5040.00,
        "expected_status": "needs_review",
        "expected_flags": ["invalid_gstin_format"],
        "extra": {},
    },
    # 13-15: Due date before invoice date
    {
        "filename": "13_due_before_invoice_date_a.pdf",
        "vendor_name": "Metro Office Supplies",
        "vendor_gstin": "07AABCM7654K1Z9",
        "buyer_name": "Delta Corp",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-013",
        "order_number": "PO-9013",
        "invoice_date": "2026-12-18",
        "due_date": "2026-12-10",
        "currency": "INR",
        "subtotal": 1500.00,
        "tax_amount": 180.00,
        "total_amount": 1680.00,
        "expected_status": "needs_review",
        "expected_flags": ["due_date_before_invoice_date"],
        "extra": {},
    },
    {
        "filename": "14_due_before_invoice_date_b.pdf",
        "vendor_name": "Rapid Couriers LLP",
        "vendor_gstin": "27AABCR2233F1Z1",
        "buyer_name": "SwiftShop",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-014",
        "order_number": "PO-9014",
        "invoice_date": "2026-12-20",
        "due_date": "2026-12-01",
        "currency": "INR",
        "subtotal": 900.00,
        "tax_amount": 162.00,
        "total_amount": 1062.00,
        "expected_status": "needs_review",
        "expected_flags": ["due_date_before_invoice_date"],
        "extra": {},
    },
    {
        "filename": "15_due_before_invoice_date_usd.pdf",
        "vendor_name": "Vector Design Studio",
        "vendor_gstin": None,
        "buyer_name": "Loom Digital",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-015",
        "order_number": "PO-9015",
        "invoice_date": "2026-12-15",
        "due_date": "2026-12-14",
        "currency": "USD",
        "subtotal": 750.00,
        "tax_amount": 0.00,
        "total_amount": 750.00,
        "expected_status": "needs_review",
        "expected_flags": ["due_date_before_invoice_date"],
        "extra": {},
    },
    # 16-18: Missing invoice number
    {
        "filename": "16_missing_invoice_number_a.pdf",
        "vendor_name": "Orbit Catering Services",
        "vendor_gstin": "27AABCO1122K1Z6",
        "buyer_name": "TechConf India",
        "buyer_gstin": None,
        "invoice_number": None,
        "order_number": "PO-9016",
        "invoice_date": "2026-12-12",
        "due_date": "2026-12-26",
        "currency": "INR",
        "subtotal": 3000.00,
        "tax_amount": 150.00,
        "total_amount": 3150.00,
        "expected_status": "needs_review",
        "expected_flags": ["missing_invoice_number"],
        "extra": {},
    },
    {
        "filename": "17_missing_invoice_number_b.pdf",
        "vendor_name": "GreenLeaf Maintenance",
        "vendor_gstin": "33AABCG5566M1Z3",
        "buyer_name": "Parkway Towers",
        "buyer_gstin": None,
        "invoice_number": None,
        "order_number": "PO-9017",
        "invoice_date": "2026-12-13",
        "due_date": "2026-12-28",
        "currency": "INR",
        "subtotal": 6000.00,
        "tax_amount": 1080.00,
        "total_amount": 7080.00,
        "expected_status": "needs_review",
        "expected_flags": ["missing_invoice_number"],
        "extra": {},
    },
    {
        "filename": "18_missing_invoice_number_usd.pdf",
        "vendor_name": "PixelForge Media",
        "vendor_gstin": None,
        "buyer_name": "Bright Labs",
        "buyer_gstin": None,
        "invoice_number": None,
        "order_number": "PO-9018",
        "invoice_date": "2026-12-14",
        "due_date": "2026-12-29",
        "currency": "USD",
        "subtotal": 400.00,
        "tax_amount": 0.00,
        "total_amount": 400.00,
        "expected_status": "needs_review",
        "expected_flags": ["missing_invoice_number"],
        "extra": {},
    },
    # 19-20: Duplicate invoices (of 01 and 03)
    {
        "filename": "19_duplicate_of_01.pdf",
        "vendor_name": "Vertex Cloud Solutions Pvt Ltd",
        "vendor_gstin": "27AABCV1234F1Z5",
        "buyer_name": "Northstar Retail LLP",
        "buyer_gstin": "07AAACN5678K1Z2",
        "invoice_number": "SYN-2026-001",
        "order_number": "PO-9001",
        "invoice_date": "2026-12-01",
        "due_date": "2026-12-31",
        "currency": "INR",
        "subtotal": 1500.00,
        "tax_amount": 270.00,
        "total_amount": 1770.00,
        "expected_status": "needs_review",
        "expected_flags": ["duplicate_invoice"],
        "extra": {},
    },
    {
        "filename": "20_duplicate_of_03.pdf",
        "vendor_name": "Sorina Industrial Supplies",
        "vendor_gstin": "33AABCS1234A1Z9",
        "buyer_name": "Ab Company",
        "buyer_gstin": "09AAMFC0376K1Z4",
        "invoice_number": "INV-X33",
        "order_number": "PO-02",
        "invoice_date": "2026-11-21",
        "due_date": "2026-12-03",
        "currency": "INR",
        "subtotal": 25700.00,
        "tax_amount": 3454.90,
        "total_amount": 29154.90,
        "expected_status": "needs_review",
        "expected_flags": ["duplicate_invoice"],
        "extra": {},
    },
    # 21-25: More clean & edge-case INR invoices
    {
        "filename": "21_clean_high_value_inr.pdf",
        "vendor_name": "Atlas Steel & Alloys",
        "vendor_gstin": "27AABCA1234M1Z0",
        "buyer_name": "Forge India",
        "buyer_gstin": "27AAACF8899Q1Z4",
        "invoice_number": "SYN-2026-021",
        "order_number": "PO-9021",
        "invoice_date": "2026-12-16",
        "due_date": "2027-01-15",
        "currency": "INR",
        "subtotal": 125000.00,
        "tax_amount": 22500.00,
        "total_amount": 147500.00,
        "expected_status": "approved",
        "expected_flags": [],
        "extra": {"vehicle_no": "MH 12 TR 8821"},
    },
    {
        "filename": "22_clean_zero_tax_inr.pdf",
        "vendor_name": "Shakti Agro Produce",
        "vendor_gstin": "09AABCS4321N1Z5",
        "buyer_name": "Organic Basket",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-022",
        "order_number": "PO-9022",
        "invoice_date": "2026-12-17",
        "due_date": "2026-12-27",
        "currency": "INR",
        "subtotal": 5400.00,
        "tax_amount": 0.00,
        "total_amount": 5400.00,
        "expected_status": "approved",
        "expected_flags": [],
        "extra": {"note": "Tax-exempt agricultural goods"},
    },
    {
        "filename": "23_multi_flag_bad_math_and_date.pdf",
        "vendor_name": "Nova Electricals",
        "vendor_gstin": "29AABCN7788K1Z7",
        "buyer_name": "Skyline Infra",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-023",
        "order_number": "PO-9023",
        "invoice_date": "2026-12-22",
        "due_date": "2026-12-10",
        "currency": "INR",
        "subtotal": 10000.00,
        "tax_amount": 1800.00,
        "total_amount": 12500.00,
        "expected_status": "needs_review",
        "expected_flags": [
            "due_date_before_invoice_date",
            "total_mismatch:11800.00!=12500.00",
        ],
        "extra": {},
    },
    {
        "filename": "24_clean_5pct_gst.pdf",
        "vendor_name": "Saffron Hospitality Pvt Ltd",
        "vendor_gstin": "07AABCS8877R1Z3",
        "buyer_name": "Summit Events",
        "buyer_gstin": None,
        "invoice_number": "SYN-2026-024",
        "order_number": "PO-9024",
        "invoice_date": "2026-12-19",
        "due_date": "2027-01-02",
        "currency": "INR",
        "subtotal": 18000.00,
        "tax_amount": 900.00,
        "total_amount": 18900.00,
        "expected_status": "approved",
        "expected_flags": [],
        "extra": {},
    },
    {
        "filename": "25_clean_12pct_gst_with_po.pdf",
        "vendor_name": "Helios Medical Devices",
        "vendor_gstin": "27AABCH6543P1Z2",
        "buyer_name": "CarePlus Clinics",
        "buyer_gstin": "27AAACC7654D1Z8",
        "invoice_number": "SYN-2026-025",
        "order_number": "PO-9025",
        "invoice_date": "2026-12-20",
        "due_date": "2027-01-19",
        "currency": "INR",
        "subtotal": 32000.00,
        "tax_amount": 3840.00,
        "total_amount": 35840.00,
        "expected_status": "approved",
        "expected_flags": [],
        "extra": {"po_date": "2026-12-05", "delivery_note": "DN-77"},
    },
]


def draw_invoice(path: Path, item: dict) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    y = 800
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, item["vendor_name"])
    y -= 20

    c.setFont("Helvetica", 10)
    if item.get("vendor_gstin"):
        c.drawString(50, y, f"Vendor GSTIN: {item['vendor_gstin']}")
        y -= 15

    c.drawString(50, y, f"Bill To: {item['buyer_name']}")
    y -= 15
    if item.get("buyer_gstin"):
        c.drawString(50, y, f"Buyer GSTIN: {item['buyer_gstin']}")
        y -= 15

    y -= 15
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "TAX INVOICE")
    y -= 20

    c.setFont("Helvetica", 10)
    if item.get("invoice_number"):
        c.drawString(50, y, f"Invoice Number: {item['invoice_number']}")
        y -= 15
    c.drawString(50, y, f"Order / PO Number: {item['order_number']}")
    y -= 15
    c.drawString(50, y, f"Invoice Date: {item['invoice_date']}")
    y -= 15
    c.drawString(50, y, f"Due Date: {item['due_date']}")
    y -= 15

    for k, v in item.get("extra", {}).items():
        label = k.replace("_", " ").title()
        c.drawString(50, y, f"{label}: {v}")
        y -= 15

    y -= 15
    c.line(50, y, 520, y)
    y -= 20

    cur = item["currency"]
    c.drawString(50, y, f"Subtotal: {cur} {item['subtotal']:.2f}")
    y -= 18
    c.drawString(50, y, f"Tax Amount: {cur} {item['tax_amount']:.2f}")
    y -= 18
    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, f"Total Amount: {cur} {item['total_amount']:.2f}")
    c.save()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for item in INVOICES:
        draw_invoice(OUT_DIR / item["filename"], item)

    gt_path = OUT_DIR / "ground_truth.json"
    gt_path.write_text(json.dumps(INVOICES, indent=2))
    print(f"Generated {len(INVOICES)} invoices and {gt_path}")


if __name__ == "__main__":
    main()
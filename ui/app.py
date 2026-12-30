import json
import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(
    page_title="Invoice Lens",
    page_icon="🧾",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

      html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      }
      .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1240px;
      }
      .topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        padding: 1rem 1.35rem;
        background: linear-gradient(135deg, #0F172A 0%, #1E3A5F 100%);
        color: #F8FAFC;
        border-radius: 16px;
        margin-bottom: 1.25rem;
        box-shadow: 0 10px 25px rgba(15, 23, 42, 0.12);
      }
      .topbar-title {
        font-size: 1.35rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        margin: 0;
      }
      .topbar-sub {
        font-size: 0.88rem;
        color: #CBD5E1;
        margin: 0.15rem 0 0 0;
      }
      .pill {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.32rem 0.75rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background: rgba(255, 255, 255, 0.14);
        color: #F8FAFC;
        border: 1px solid rgba(255, 255, 255, 0.2);
        white-space: nowrap;
      }
      .sheet-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 1.35rem 1.5rem;
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
      }
      .sheet-head {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 1rem;
        padding-bottom: 0.9rem;
        margin-bottom: 1rem;
        border-bottom: 1px solid #EDF2F7;
      }
      .kv-row {
        display: flex;
        justify-content: space-between;
        padding: 0.52rem 0;
        border-bottom: 1px dashed #E2E8F0;
        font-size: 0.93rem;
      }
      .kv-row:last-child {
        border-bottom: none;
      }
      .kv-label {
        color: #64748B;
        font-weight: 500;
      }
      .kv-val {
        color: #0F172A;
        font-weight: 600;
        text-align: right;
      }
      .total-highlight {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        margin-top: 0.85rem;
        padding: 0.85rem 1rem;
        border-radius: 12px;
        background: #F1F5F9;
        font-weight: 700;
        color: #0F172A;
      }
      .badge-approved {
        background: #DCFCE7;
        color: #166534;
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.78rem;
      }
      .badge-review {
        background: #FEF3C7;
        color: #92400E;
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
        font-weight: 600;
        font-size: 0.78rem;
      }
      .stTabs [data-baseweb="tab-list"] {
        gap: 0.5rem;
      }
      .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 0.5rem 1rem;
        font-weight: 600;
      }
      #MainMenu {visibility: hidden;}
      footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="topbar">
      <div>
        <p class="topbar-title">Invoice Lens</p>
        <p class="topbar-sub">Local OCR · Ollama Extraction · Rule Validation · Review Workspace</p>
      </div>
      <div class="pill">Local Ollama Only</div>
    </div>
    """,
    unsafe_allow_html=True,
)


def _api_get(path: str, params: dict | None = None):
    resp = requests.get(f"{API_BASE_URL}{path}", params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _api_patch(path: str, payload: dict):
    resp = requests.patch(f"{API_BASE_URL}{path}", json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def _api_post_file(path: str, filename: str, content: bytes, content_type: str):
    files = {"file": (filename, content, content_type)}
    resp = requests.post(f"{API_BASE_URL}{path}", files=files, timeout=180)
    resp.raise_for_status()
    return resp.json()


def _fmt_money(amount, currency: str | None) -> str:
    if amount is None:
        return "—"
    prefix = f"{currency} " if currency else ""
    return f"{prefix}{float(amount):,.2f}"


def _render_invoice_sheet(record: dict) -> None:
    status = record.get("review_status", "pending_review")
    badge_class = "badge-approved" if status == "approved" else "badge-review"
    vendor = record.get("vendor_name") or "Unknown Vendor"
    inv_num = record.get("invoice_number") or "NO-INV"
    currency = record.get("currency")

    rows = [
        ("Invoice Number", inv_num),
        ("Order / PO", record.get("order_number") or "—"),
        ("Invoice Date", record.get("invoice_date") or "—"),
        ("Due Date", record.get("due_date") or "—"),
        ("Tax ID / GSTIN", record.get("tax_id") or "—"),
        ("Extraction Mode", record.get("extraction_mode") or "—"),
        ("Subtotal", _fmt_money(record.get("subtotal"), currency)),
        ("Tax Amount", _fmt_money(record.get("tax_amount"), currency)),
    ]
    rows_html = "".join(
        f'<div class="kv-row"><span class="kv-label">{k}</span><span class="kv-val">{v}</span></div>'
        for k, v in rows
    )

    st.markdown(
        f"""
        <div class="sheet-card">
          <div class="sheet-head">
            <div>
              <div style="font-size:0.78rem;color:#64748B;font-weight:600;">RECORD #{record.get("id")}</div>
              <div style="font-size:1.15rem;font-weight:700;color:#0F172A;">{vendor}</div>
            </div>
            <span class="{badge_class}">{status}</span>
          </div>
          {rows_html}
          <div class="total-highlight">
            <span>Total</span>
            <span style="font-size:1.15rem;">{_fmt_money(record.get("total_amount"), currency)}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    flags = record.get("validation_flags") or []
    if flags:
        st.warning("Flagged for review: " + ", ".join(flags))
    else:
        st.success("All deterministic validation checks passed.")

    with st.expander("Raw extracted payload"):
        st.json(record)


with st.sidebar:
    st.markdown("### Connection")
    st.code(API_BASE_URL, language=None)
    if st.button("Check API Health", use_container_width=True):
        try:
            health = _api_get("/health")
            st.success(f"API healthy: {health.get('status', 'ok')}")
        except requests.RequestException as exc:
            st.error(f"Unreachable: {exc}")

    st.divider()
    st.markdown("### Recent Invoices")
    try:
        recent = _api_get("/invoices")[:5]
        if recent:
            for item in recent:
                st.caption(
                    f"#{item['id']} · {item.get('vendor_name') or item['source_file']} "
                    f"({item['review_status']})"
                )
        else:
            st.caption("No invoices stored yet.")
    except requests.RequestException:
        st.caption("Start API to view recent records.")

tab_upload, tab_review, tab_analytics = st.tabs(
    ["Upload & Summarize", "Review Queue", "Analytics & Export"]
)

with tab_upload:
    left, right = st.columns([1.05, 1.15], gap="large")

    with left:
        st.markdown('<div class="sheet-card">', unsafe_allow_html=True)
        st.markdown("#### Upload Invoice")
        st.caption("Digital PDFs use native text; scanned PDFs/images use OCR + local Ollama.")
        uploaded = st.file_uploader(
            "Choose a file",
            type=["pdf", "png", "jpg", "jpeg", "tif", "tiff", "bmp", "webp"],
            label_visibility="collapsed",
        )
        if uploaded is not None and uploaded.type and uploaded.type.startswith("image/"):
            st.image(uploaded.getvalue(), caption=uploaded.name, use_container_width=True)

        run_clicked = st.button(
            "Extract & Validate",
            type="primary",
            disabled=uploaded is None,
            use_container_width=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        if uploaded is not None and run_clicked:
            try:
                with st.status("Running local pipeline...", expanded=True) as status_box:
                    st.write("Reading PDF / cleaning image with OCR...")
                    record = _api_post_file(
                        "/invoices/upload",
                        uploaded.name,
                        uploaded.getvalue(),
                        uploaded.type or "application/octet-stream",
                    )
                    st.write("Applying schema checks, rules & saving to SQLite...")
                    status_box.update(label="Extraction complete", state="complete")
                st.session_state["last_extracted_record"] = record
            except (requests.RequestException, ValueError, json.JSONDecodeError) as exc:
                st.error(f"Extraction failed: {exc}")

        last_record = st.session_state.get("last_extracted_record")
        if last_record:
            _render_invoice_sheet(last_record)
        else:
            st.markdown(
                """
                <div class="sheet-card" style="text-align:center;color:#64748B;padding:3rem 1.5rem;">
                  <div style="font-size:1.05rem;font-weight:600;color:#334155;">No summary yet</div>
                  <p style="margin:0.35rem 0 0 0;font-size:0.9rem;">
                    Upload an invoice on the left and click <strong>Extract &amp; Validate</strong>.
                  </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

with tab_review:
    status_filter = st.selectbox(
        "Filter queue",
        options=["all", "needs_review", "pending_review", "approved", "rejected"],
        key="review_status_filter",
    )
    params = None if status_filter == "all" else {"status": status_filter}

    try:
        invoices = _api_get("/invoices", params=params)
    except requests.RequestException as exc:
        st.error(f"Could not load invoices: {exc}")
        invoices = []

    if not invoices:
        st.info("No invoices match the current filter.")
    else:
        labels = {
            inv["id"]: (
                f"#{inv['id']} · {inv.get('vendor_name') or inv['source_file']} · "
                f"{inv.get('invoice_number') or 'NO-INV'} · {inv['review_status']}"
            )
            for inv in invoices
        }
        selected_id = st.selectbox(
            "Select invoice",
            options=list(labels.keys()),
            format_func=lambda i: labels[i],
            key="selected_invoice_id",
        )
        selected = next(inv for inv in invoices if inv["id"] == selected_id)
        st.caption(f"Source file: `{selected['source_file']}` · Model: `{selected['model_name']}`")

        if selected.get("validation_flags"):
            st.warning("Flags: " + ", ".join(selected["validation_flags"]))

        with st.form(key=f"review_form_{selected_id}"):
            col1, col2 = st.columns(2)
            with col1:
                vendor_name = st.text_input("Vendor Name", value=selected.get("vendor_name") or "")
                invoice_number = st.text_input(
                    "Invoice Number", value=selected.get("invoice_number") or ""
                )
                invoice_date = st.text_input("Invoice Date", value=selected.get("invoice_date") or "")
                tax_id = st.text_input("Tax ID", value=selected.get("tax_id") or "")
            with col2:
                subtotal = st.number_input(
                    "Subtotal", value=float(selected.get("subtotal") or 0.0), step=0.01
                )
                tax_amount = st.number_input(
                    "Tax Amount", value=float(selected.get("tax_amount") or 0.0), step=0.01
                )
                total_amount = st.number_input(
                    "Total Amount", value=float(selected.get("total_amount") or 0.0), step=0.01
                )
                status_choices = ["pending_review", "needs_review", "approved", "rejected"]
                current_status = selected.get("review_status", "pending_review")
                idx = status_choices.index(current_status) if current_status in status_choices else 0
                review_status = st.selectbox("Review Status", options=status_choices, index=idx)

            if st.form_submit_button("Save Review", type="primary"):
                payload = {
                    "vendor_name": vendor_name or None,
                    "invoice_number": invoice_number or None,
                    "invoice_date": invoice_date or None,
                    "tax_id": tax_id or None,
                    "subtotal": subtotal,
                    "tax_amount": tax_amount,
                    "total_amount": total_amount,
                    "review_status": review_status,
                }
                try:
                    updated = _api_patch(f"/invoices/{selected_id}/review", payload)
                    st.success(f"Updated invoice #{updated['id']}")
                    st.rerun()
                except requests.RequestException as exc:
                    st.error(f"Save failed: {exc}")

with tab_analytics:
    try:
        summary = _api_get("/reports/summary")
        all_invoices = _api_get("/invoices")
    except requests.RequestException as exc:
        st.error(f"Could not load analytics: {exc}")
        summary, all_invoices = None, []

    if summary:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Invoices", summary["total_invoices"])
        m2.metric("Approved", summary["approved_count"])
        m3.metric("Total Spend", f"{summary['total_spend']:,.2f}")
        m4.metric("Total Tax", f"{summary['total_tax']:,.2f}")

    if all_invoices:
        df = pd.DataFrame(all_invoices)
        if {"vendor_name", "total_amount"}.issubset(df.columns):
            fig = px.bar(
                df,
                x="vendor_name",
                y="total_amount",
                color="review_status",
                title="Spend by Vendor",
                color_discrete_map={
                    "approved": "#15803D",
                    "needs_review": "#D97706",
                    "pending_review": "#0F4C81",
                    "rejected": "#DC2626",
                },
            )
            fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                margin={"t": 48, "b": 20, "l": 10, "r": 10},
            )
            st.plotly_chart(fig, use_container_width=True)

        st.dataframe(df, use_container_width=True)
        st.download_button(
            "Download CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="invoices_export.csv",
            mime="text/csv",
        )
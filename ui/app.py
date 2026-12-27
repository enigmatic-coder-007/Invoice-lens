import os

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(page_title="Invoice Lens", layout="wide")
st.title("Invoice Lens — Review & Analytics")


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


with st.sidebar:
    st.caption(f"API: `{API_BASE_URL}`")
    if st.button("Check API Health"):
        try:
            health = _api_get("/health")
            st.success(f"API OK: {health.get('status')}")
        except requests.RequestException as exc:
            st.error(f"API unreachable: {exc}")

tab_upload, tab_review, tab_analytics = st.tabs(
    ["Upload Invoice", "Review Queue", "Analytics & Export"]
)

with tab_upload:
    st.subheader("Upload & Extract")
    uploaded = st.file_uploader(
        "Choose an invoice PDF or image",
        type=["pdf", "png", "jpg", "jpeg", "tif", "tiff", "bmp", "webp"],
    )
    if uploaded is not None and st.button("Extract & Save", type="primary"):
        try:
            record = _api_post_file(
                "/invoices/upload",
                uploaded.name,
                uploaded.getvalue(),
                uploaded.type or "application/octet-stream",
            )
            st.success(
                f"Saved invoice #{record['id']} (status: {record['review_status']})"
            )
            st.json(record)
        except requests.RequestException as exc:
            st.error(f"Upload failed: {exc}")

with tab_review:
    st.subheader("Human-in-the-Loop Review")
    status_filter = st.selectbox(
        "Filter by status",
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
                f"#{inv['id']} | {inv['source_file']} | "
                f"{inv.get('invoice_number') or 'NO-INV'} | {inv['review_status']}"
            )
            for inv in invoices
        }
        selected_id = st.selectbox(
            "Select invoice to review",
            options=list(labels.keys()),
            format_func=lambda i: labels[i],
            key="selected_invoice_id",
        )
        selected = next(inv for inv in invoices if inv["id"] == selected_id)

        if selected.get("validation_flags"):
            st.warning(f"Flags: {', '.join(selected['validation_flags'])}")

        with st.form(key=f"review_form_{selected_id}"):
            col1, col2 = st.columns(2)
            with col1:
                vendor_name = st.text_input(
                    "Vendor Name", value=selected.get("vendor_name") or ""
                )
                invoice_number = st.text_input(
                    "Invoice Number", value=selected.get("invoice_number") or ""
                )
                invoice_date = st.text_input(
                    "Invoice Date", value=selected.get("invoice_date") or ""
                )
                tax_id = st.text_input("Tax ID", value=selected.get("tax_id") or "")
            with col2:
                subtotal = st.number_input(
                    "Subtotal",
                    value=float(selected.get("subtotal") or 0.0),
                    step=0.01,
                )
                tax_amount = st.number_input(
                    "Tax Amount",
                    value=float(selected.get("tax_amount") or 0.0),
                    step=0.01,
                )
                total_amount = st.number_input(
                    "Total Amount",
                    value=float(selected.get("total_amount") or 0.0),
                    step=0.01,
                )
                status_choices = [
                    "pending_review",
                    "needs_review",
                    "approved",
                    "rejected",
                ]
                current_status = selected.get("review_status", "pending_review")
                idx = (
                    status_choices.index(current_status)
                    if current_status in status_choices
                    else 0
                )
                review_status = st.selectbox(
                    "Review Status", options=status_choices, index=idx
                )

            submitted = st.form_submit_button("Save Review", type="primary")
            if submitted:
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
                saved = False
                try:
                    updated = _api_patch(f"/invoices/{selected_id}/review", payload)
                    st.success(f"Updated invoice #{updated['id']}")
                    saved = True
                except requests.RequestException as exc:
                    st.error(f"Save failed: {exc}")
                if saved:
                    st.rerun()

with tab_analytics:
    st.subheader("Spend, Tax & CSV Export")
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
        if "vendor_name" in df and "total_amount" in df:
            fig_vendor = px.bar(
                df,
                x="vendor_name",
                y="total_amount",
                color="review_status",
                title="Invoice Totals by Vendor",
            )
            st.plotly_chart(fig_vendor, use_container_width=True)

        st.dataframe(df, use_container_width=True)
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download CSV",
            data=csv_bytes,
            file_name="invoices_export.csv",
            mime="text/csv",
        )

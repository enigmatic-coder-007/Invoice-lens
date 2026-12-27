import json
import os
import re

import requests

from pipeline.schemas import ExtractedInvoice

DEFAULT_OLLAMA_URL = (
    os.getenv("OLLAMA_HOST")
    or os.getenv("OLLAMA_BASE_URL")
    or "http://localhost:11434"
)
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

SYSTEM_PROMPT = (
    "You are an invoice data extraction assistant. "
    "Extract only information explicitly present in the invoice text. "
    "Return a single JSON object with exactly these keys: "
    "vendor_name, invoice_number, order_number, invoice_date, due_date, "
    "currency, subtotal, tax_amount, total_amount, tax_id. "
    "Use null for any missing field. Do not guess or calculate missing values. "
    "Format dates as YYYY-MM-DD when possible. "
    "For subtotal, tax_amount, and total_amount, return plain JSON numbers "
    "without currency symbols or commas (for example, 93.5)."
)


def _strip_code_fences(raw_text: str) -> str:
    """Remove optional markdown code fences around a JSON response."""
    cleaned = raw_text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, flags=re.DOTALL)
    return match.group(1).strip() if match else cleaned


def extract_invoice_fields(
    invoice_text: str,
    model: str = DEFAULT_MODEL,
    base_url: str = DEFAULT_OLLAMA_URL,
    timeout: int = 120,
) -> tuple[ExtractedInvoice, str]:
    """Send raw invoice text to Ollama and validate the JSON with Pydantic."""
    url = f"{base_url.rstrip('/')}/api/chat"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Extract invoice fields from:\n\n{invoice_text}",
            },
        ],
        "format": "json",
        "stream": False,
        "options": {"temperature": 0},
    }

    response = requests.post(url, json=payload, timeout=timeout)
    response.raise_for_status()

    raw_content = response.json()["message"]["content"]
    cleaned_json = _strip_code_fences(raw_content)
    parsed_data = json.loads(cleaned_json)

    invoice = ExtractedInvoice.model_validate(parsed_data)
    return invoice, cleaned_json

# Invoice-lens
December internship
Invoice Lens is an end-to-end, privacy-first invoice processing and review application built as a single GitHub repository. It turns digital PDFs, scanned documents, and invoice images into structured records, runs deterministic validation rules, supports human-in-the-loop review, and provides spend/tax analytics—keeping LLM inference local on your own hardware via Ollama rather than sending sensitive invoices to third-party cloud LLM APIs.

How It Works
Ingestion & OCR (pipeline/): Reads digital PDFs directly with pdfplumber, renders scanned pages via pdf2image / Poppler, cleans noisy or low-contrast images with OpenCV/Pillow, and extracts text with Tesseract (pytesseract).
Local LLM Extraction: Sends extracted text to a local Ollama model (such as llama3.2:3b, with qwen2.5 or mistral options) to return structured JSON fields.
Validation & Persistence: Enforces schemas with Pydantic, applies regex fallbacks, runs business-rule checks (math mismatches, tax IDs, dates, duplicates), and stores records and review states in SQLite via SQLAlchemy.
API & UI (api/, ui/): Exposes upload, review, and reporting endpoints with FastAPI/Uvicorn, paired with a Streamlit + Plotly web interface for uploading invoices, editing/approving records, viewing charts, and exporting CSVs.
Containerized Stack: Orchestrates api, ui, and ollama with Docker Compose and persistent volumes so dependencies and data survive restarts, backed by Ruff linting, synthetic test invoices, and pytest checks.

Scope & Design Notes
Model weights stay local: Configuration, Dockerfiles, tests, and docs live in Git, while multi-gigabyte Ollama model weights are pulled locally rather than committed to the repository.
Release discipline: Developed across feature branches and Pull Requests with a v1.0 target, keeping optional extras (such as line-item tables or vision LLMs) out of the core release.
from pathlib import Path

import pytesseract
from PIL import Image

from pipeline.image_cleaner import clean_invoice_image


def _to_pil_image(image: str | Path | Image.Image) -> Image.Image:
    """Load a file path into a PIL Image or return an existing PIL Image."""
    if isinstance(image, (str, Path)):
        path = Path(image)
        if not path.exists():
            raise FileNotFoundError(f"Image file not found: {path}")
        with Image.open(path) as img:
            return img.copy()

    if isinstance(image, Image.Image):
        return image

    raise TypeError(f"Unsupported image input type: {type(image)}")


def extract_text_from_image(
    image: str | Path | Image.Image,
    preprocess: bool = True,
    lang: str = "eng",
    psm: int = 6,
) -> str:
    """Extract text from an invoice image using Tesseract OCR.

    Args:
        image: Path to an image file or an existing PIL Image.
        preprocess: If True, clean the image with OpenCV/CLAHE before OCR.
        lang: Tesseract language code (default "eng").
        psm: Tesseract Page Segmentation Mode (default 6: assume a single
            uniform block of text).

    Returns:
        Extracted raw text with leading/trailing whitespace stripped.
    """
    pil_img = _to_pil_image(image)
    target_img = clean_invoice_image(pil_img) if preprocess else pil_img
    config = f"--psm {psm}"
    text = pytesseract.image_to_string(target_img, lang=lang, config=config)
    return text.strip()
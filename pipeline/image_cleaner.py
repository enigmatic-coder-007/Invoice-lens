from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def _to_bgr_array(image: str | Path | Image.Image | np.ndarray) -> np.ndarray:
    """Convert a file path, PIL Image, or NumPy array into an OpenCV BGR array."""
    if isinstance(image, (str, Path)):
        path = Path(image)
        if not path.exists():
            raise FileNotFoundError(f"Image file not found: {path}")
        bgr = cv2.imread(str(path))
        if bgr is None:
            raise ValueError(f"Could not read image file: {path}")
        return bgr

    if isinstance(image, Image.Image):
        rgb = np.array(image.convert("RGB"))
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    if isinstance(image, np.ndarray):
        if image.ndim == 2:
            return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
        return image

    raise TypeError(f"Unsupported image input type: {type(image)}")


def clean_invoice_image(
    image: str | Path | Image.Image | np.ndarray,
    output_path: str | Path | None = None,
) -> Image.Image:
    """Clean a scanned or photographed invoice image for OCR.

    Steps:
    1. Convert input to grayscale.
    2. Boost local contrast (CLAHE) to handle shadows or uneven lighting.
    3. Gently reduce speckle/grain noise while keeping text edges crisp.

    Args:
        image: File path, PIL Image, or OpenCV/NumPy image array.
        output_path: Optional path to save the cleaned image for inspection.

    Returns:
        A cleaned PIL Image in grayscale ("L") mode ready for OCR.
    """
    bgr = _to_bgr_array(image)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

    # Enhance local contrast so faint ink/text stands out against background
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    # Light denoising to smooth background grain without blurring thin digits
    denoised = cv2.fastNlMeansDenoising(
        enhanced,
        h=10,
        templateWindowSize=7,
        searchWindowSize=21,
    )

    cleaned_pil = Image.fromarray(denoised, mode="L")

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        cleaned_pil.save(out)

    return cleaned_pil
"""Optional OCR processor for image-only PDF pages using Tesseract."""

from dataclasses import dataclass
import shutil

from config import get_settings


@dataclass(frozen=True)
class OcrResult:
    """Outcome of attempting OCR on a rendered page image."""

    text: str
    succeeded: bool
    warning: str | None = None


def is_ocr_available() -> bool:
    """Return True when OCR is enabled and Tesseract binary is reachable."""
    settings = get_settings()
    if not settings.enable_ocr:
        return False
    return shutil.which("tesseract") is not None


def ocr_image_bytes(image_bytes: bytes) -> OcrResult:
    """Run Tesseract OCR on PNG/JPEG image bytes if enabled and available."""
    settings = get_settings()
    if not settings.enable_ocr:
        return OcrResult(
            text="",
            succeeded=False,
            warning="This page appears to be a scanned image. Text could not be read because OCR is currently turned off.",
        )

    if shutil.which("tesseract") is None:
        return OcrResult(
            text="",
            succeeded=False,
            warning="This page appears to be a scanned image, and OCR is not available on this server.",
        )

    try:
        import io
        from PIL import Image
        import pytesseract

        image = Image.open(io.BytesIO(image_bytes))
        extracted = pytesseract.image_to_string(image).strip()
        if not extracted:
            return OcrResult(
                text="",
                succeeded=False,
                warning="OCR completed but produced no readable text on this page.",
            )
        return OcrResult(text=extracted, succeeded=True, warning=None)
    except Exception as exc:
        return OcrResult(
            text="",
            succeeded=False,
            warning=f"OCR processing failed: {type(exc).__name__}",
        )

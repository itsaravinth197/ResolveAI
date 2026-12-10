"""Document ingestion: text extraction (TXT, PDF via PyMuPDF, images via OCR when available) and field extraction.

Everything degrades gracefully: a malformed or unreadable file yields warnings, never an exception."""
from __future__ import annotations
import io, re
from pathlib import Path

ALLOWED = {".txt", ".pdf", ".jpg", ".jpeg", ".png"}
MAX_BYTES = 10 * 1024 * 1024
KINDS = ["customer_photo", "seller_photo", "delivery_proof", "dispatch_proof", "courier_report", "bank_statement", "gateway_statement", "invoice", "policy", "unboxing_video", "other"]

try:
    import pytesseract  # type: ignore
    import shutil
    OCR_OK = bool(shutil.which("tesseract"))
except Exception:  # pragma: no cover
    pytesseract, OCR_OK = None, False


def ocr_available() -> bool:
    return OCR_OK


def extract_fields(text: str) -> dict:
    t = text or ""
    uniq = lambda xs: sorted(set(xs))
    amounts = [float(a.replace(",", "")) for a in re.findall(r"(?:₹|Rs\.?|INR)\s?([\d,]+(?:\.\d+)?)", t) if a.replace(",", "").replace(".", "").isdigit()]
    return dict(order_ids=uniq(re.findall(r"\bORD-[A-Z0-9]+\b", t)), txn_ids=uniq(re.findall(r"\b(?:TXN|UTR|PAY)-[A-Z0-9]{4,}\b", t)),
                amounts=uniq(amounts), dates=uniq(re.findall(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2})?\b", t))[:10],
                serials=uniq([m.upper() for m in re.findall(r"serial(?:\s*(?:number|no\.?))?\s*[:#]?\s*([A-Z0-9-]{5,})", t, re.I)]),
                keywords=[k for k in ("OTP", "signature", "damaged", "cracked", "refund", "delivered") if re.search(k, t, re.I)])


def _pdf(data: bytes, warnings: list) -> str:
    import fitz  # PyMuPDF
    doc = fitz.open(stream=data, filetype="pdf")
    text = "\n".join(p.get_text() for p in doc)
    if len(text.strip()) < 20:
        if OCR_OK:
            from PIL import Image
            parts = []
            for p in list(doc)[:5]:
                pix = p.get_pixmap(dpi=150)
                parts.append(pytesseract.image_to_string(Image.open(io.BytesIO(pix.tobytes("png")))))
            text = "\n".join(parts)
            warnings.append("PDF had no text layer; text recovered with OCR (may contain errors).")
        else:
            warnings.append("PDF has no text layer and OCR is not installed; content was not read.")
    return text


def _image(data: bytes, warnings: list, fields_extra: dict) -> str:
    from PIL import Image, ExifTags
    img = Image.open(io.BytesIO(data)); img.load()
    try:
        exif = img.getexif()
        tags = {ExifTags.TAGS.get(k, k): v for k, v in exif.items()}
        sub = exif.get_ifd(0x8769) if hasattr(exif, "get_ifd") else {}
        sub = {ExifTags.TAGS.get(k, k): v for k, v in sub.items()}
        cap = sub.get("DateTimeOriginal") or tags.get("DateTime")
        if cap:
            fields_extra["captured_at"] = str(cap).replace(":", "-", 2).replace(" ", "T")
    except Exception:
        pass
    if OCR_OK:
        return pytesseract.image_to_string(img)
    warnings.append("OCR is not installed; the image is stored and hashed but its text was not read. Condition claims in photos are never interpreted automatically.")
    return ""


def process_upload(filename: str, data: bytes) -> dict:
    ext = Path(filename).suffix.lower()
    warnings, extra, text = [], {}, ""
    if ext not in ALLOWED:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: PDF, JPG, PNG, TXT.")
    if len(data) > MAX_BYTES:
        raise ValueError("File is larger than 10 MB.")
    if not data:
        raise ValueError("File is empty.")
    try:
        if ext == ".txt":
            text = data.decode("utf-8", errors="replace")
        elif ext == ".pdf":
            text = _pdf(data, warnings)
        else:
            text = _image(data, warnings, extra)
    except Exception as ex:
        warnings.append(f"Could not read this file ({type(ex).__name__}); it was stored and hashed but not parsed.")
    fields = extract_fields(text); fields.update(extra)
    mime = {".txt": "text/plain", ".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}[ext]
    return dict(text=text, extracted=dict(fields=fields, method="regex field extraction" + (" + OCR" if OCR_OK and ext != ".txt" else "")), warnings=warnings, mime=mime)

"""PaddleOCR sarmalayici. Model ilk kullanimda yuklenir (lazy, process basina bir kez)."""
import io
import logging
import threading
from typing import List

import numpy as np
from PIL import Image

from app.core.config import settings

logger = logging.getLogger(__name__)
_ocr = None
_lock = threading.Lock()
MAX_PDF_PAGES = 5


def _get_ocr():
    global _ocr
    with _lock:
        if _ocr is None:
            from paddleocr import PaddleOCR

            logger.info("PaddleOCR yükleniyor (lang=%s)...", settings.OCR_LANG)
            _ocr = PaddleOCR(use_angle_cls=True, lang=settings.OCR_LANG, show_log=False)
    return _ocr


def _group_lines(result) -> str:
    """OCR kutularini satirlara birlestirir (urun adi ile fiyat ayni satirda kalsin)."""
    boxes = []
    for page in result or []:
        for det in page or []:
            pts, (text, conf) = det[0], det[1]
            ys = [p[1] for p in pts]
            xs = [p[0] for p in pts]
            boxes.append({"text": text, "y": sum(ys) / 4, "x": min(xs), "h": max(ys) - min(ys)})
    if not boxes:
        return ""
    boxes.sort(key=lambda b: b["y"])
    med_h = float(np.median([b["h"] for b in boxes])) or 10.0
    lines: List[List[dict]] = []
    for b in boxes:
        if lines and abs(b["y"] - np.mean([x["y"] for x in lines[-1]])) < 0.6 * med_h:
            lines[-1].append(b)
        else:
            lines.append([b])
    return "\n".join("  ".join(t["text"] for t in sorted(l, key=lambda t: t["x"])) for l in lines)


def ocr_image_bytes(data: bytes) -> str:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    if max(img.size) > 2600:
        img.thumbnail((2600, 2600))
    return _group_lines(_get_ocr().ocr(np.array(img), cls=True))


def extract_text(data: bytes, content_type: str) -> str:
    """Goruntu -> OCR. PDF -> once metin katmani, yoksa sayfayi goruntuye cevirip OCR."""
    if content_type == "application/pdf":
        import fitz  # PyMuPDF

        parts: List[str] = []
        with fitz.open(stream=data, filetype="pdf") as doc:
            for i, page in enumerate(doc):
                if i >= MAX_PDF_PAGES:
                    break
                text = page.get_text().strip()
                if len(text) < 40:  # taranmis sayfa
                    pix = page.get_pixmap(dpi=200)
                    text = ocr_image_bytes(pix.tobytes("png"))
                parts.append(text)
        return "\n".join(parts)
    return ocr_image_bytes(data)

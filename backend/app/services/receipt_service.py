"""Fis isleme hatti (sync). Hem Celery task'i hem demo veri uretimi bunu kullanir."""
import logging
import uuid
from datetime import timedelta
from decimal import Decimal
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import s3
from app.core.config import settings
from app.core.database import sync_session
from app.models import Notification, Receipt, ReceiptEmbedding, ReceiptItem
from app.schemas import ExtractedReceipt
from app.services import ai_service, ocr_service

logger = logging.getLogger(__name__)


def build_embedding_text(r: Receipt) -> str:
    items = ", ".join(f"{i.name} ({float(i.price):.2f} TL)" for i in r.items[:30])
    return (
        f"{r.merchant_name} | kategori: {r.category} | tarih: {r.receipt_date} | "
        f"toplam: {float(r.total_amount or 0):.2f} {r.currency} | Ã¼rÃ¼nler: {items}"
    )


def apply_extraction(session: Session, receipt: Receipt, ex: ExtractedReceipt, raw_text: Optional[str]) -> None:
    receipt.merchant_name = ex.merchant_name[:255]
    receipt.receipt_date = ex.date
    receipt.total_amount = Decimal(str(round(ex.total_amount, 2)))
    receipt.currency = ex.currency or "TRY"
    receipt.category = ex.category
    receipt.raw_text = raw_text
    receipt.items.clear()
    session.flush()
    for it in ex.items:
        receipt.items.append(
            ReceiptItem(name=it.name, quantity=Decimal(str(it.quantity)), price=Decimal(str(round(it.price, 2))))
        )
    session.flush()


def upsert_embedding(session: Session, receipt: Receipt) -> None:
    content = build_embedding_text(receipt)
    vec = ai_service.embed_text(content)
    emb = session.execute(
        select(ReceiptEmbedding).where(ReceiptEmbedding.receipt_id == receipt.id)
    ).scalar_one_or_none()
    if emb:
        emb.content, emb.embedding = content, vec
    else:
        session.add(ReceiptEmbedding(receipt_id=receipt.id, user_id=receipt.user_id, content=content, embedding=vec))
    session.flush()


def check_anomaly(session: Session, receipt: Receipt) -> Optional[Notification]:
    """Generate an alert when spending exceeds the recent category average."""
    if not receipt.receipt_date or receipt.total_amount is None or not receipt.category:
        return None

    since = receipt.receipt_date - timedelta(days=90)

    avg, cnt = session.execute(
        select(func.avg(Receipt.total_amount), func.count(Receipt.id)).where(
            Receipt.user_id == receipt.user_id,
            Receipt.category == receipt.category,
            Receipt.status == "COMPLETED",
            Receipt.id != receipt.id,
            Receipt.receipt_date >= since,
            Receipt.receipt_date <= receipt.receipt_date,
        )
    ).one()

    if not avg or cnt < settings.ANOMALY_MIN_SAMPLES:
        return None

    avg_f = float(avg)
    total_f = float(receipt.total_amount)

    if total_f <= avg_f * settings.ANOMALY_THRESHOLD:
        return None

    pct = (total_f / avg_f - 1) * 100

    category_labels = {
        "Market": "Groceries",
        "Yeme-İçme": "Food & Dining",
        "Fatura": "Utilities",
        "Ulaşım": "Transportation",
        "Giyim": "Clothing",
        "Diğer": "Other",
    }

    category = category_labels.get(receipt.category, receipt.category)

    note = Notification(
        user_id=receipt.user_id,
        receipt_id=receipt.id,
        title="High Spending Alert",
        message=(
            f"Your spending at {receipt.merchant_name} "
            f"({total_f:,.2f} TRY) is {pct:.0f}% above the "
            f"3-month average for {category} "
            f"({avg_f:,.2f} TRY)."
        ),
    )

    session.add(note)
    session.flush()

    logger.info(
        "Spending anomaly notification created: receipt=%s pct=%.0f",
        receipt.id,
        pct,
    )

    return note

def process_receipt(receipt_id: str) -> None:
    """Worker akisi: MinIO -> OCR -> LLM JSON -> DB -> embedding -> anomali -> COMPLETED."""
    rid = uuid.UUID(receipt_id)
    # Adim 1: dosyayi oku (ayri kisa transaction)
    with sync_session() as session:
        receipt = session.get(Receipt, rid)
        if not receipt:
            logger.error("FiÅŸ bulunamadÄ±: %s", receipt_id)
            return
        file_key, content_type = receipt.file_key, receipt.content_type or "image/jpeg"

    try:
        data = s3.download_bytes(file_key)
        raw_text = ocr_service.extract_text(data, content_type)
        logger.info("OCR tamam receipt=%s karakter=%d", receipt_id, len(raw_text))
        extracted = ai_service.parse_receipt_text(raw_text)
        with sync_session() as session:
            receipt = session.get(Receipt, rid)
            apply_extraction(session, receipt, extracted, raw_text)
            upsert_embedding(session, receipt)
            check_anomaly(session, receipt)
            receipt.status = "COMPLETED"
            receipt.error_message = None
        logger.info("FiÅŸ iÅŸlendi: %s", receipt_id)
    except Exception as exc:
        logger.exception("FiÅŸ iÅŸlenemedi: %s", receipt_id)
        with sync_session() as session:
            receipt = session.get(Receipt, rid)
            if receipt:
                receipt.status = "FAILED"
                receipt.error_message = str(exc)[:500]


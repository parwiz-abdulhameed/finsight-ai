import logging
import random
import uuid
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core import s3
from app.core.config import settings
from app.core.database import get_db
from app.demo import sample_receipts
from app.models import Receipt, User
from app.schemas import ReceiptOut, UploadAccepted
from app.worker.tasks import process_receipt_task

router = APIRouter(prefix="/receipts", tags=["receipts"])
logger = logging.getLogger(__name__)

ALLOWED = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "application/pdf": "pdf"}


async def _create_and_enqueue(db: AsyncSession, user: User, data: bytes, filename: str, ctype: str, is_demo=False) -> Receipt:
    rid = uuid.uuid4()
    key = f"{user.id}/{rid}.{ALLOWED[ctype]}"
    try:
        await run_in_threadpool(s3.upload_bytes, key, data, ctype)
    except Exception:
        logger.exception("MinIO yükleme hatası")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Dosya depolamaya kaydedilemedi")
    receipt = Receipt(id=rid, user_id=user.id, status="PROCESSING", file_key=key,
                      original_filename=filename[:255], content_type=ctype, is_demo=is_demo)
    db.add(receipt)
    await db.commit()
    try:
        process_receipt_task.delay(str(rid))
    except Exception:
        logger.exception("Celery kuyruğuna eklenemedi")
        receipt.status, receipt.error_message = "FAILED", "İşlem kuyruğuna eklenemedi"
        await db.commit()
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "İşlem kuyruğu şu an kullanılamıyor")
    return receipt


@router.post("/upload", response_model=UploadAccepted, status_code=status.HTTP_202_ACCEPTED)
async def upload_receipt(file: UploadFile = File(...), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    ctype = file.content_type or ""
    if ctype not in ALLOWED:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Sadece JPG, PNG, WEBP veya PDF yüklenebilir")
    limit = settings.MAX_UPLOAD_MB * 1024 * 1024
    data = await file.read(limit + 1)
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Dosya boş")
    if len(data) > limit:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"Dosya {settings.MAX_UPLOAD_MB} MB'ı aşamaz")
    receipt = await _create_and_enqueue(db, user, data, file.filename or "fis", ctype)
    return UploadAccepted(id=receipt.id, status=receipt.status)


@router.post("/demo/seed")
async def demo_seed(user: User = Depends(get_current_user)):
    """Demo Modu 1: Son 4 aya yayılan örnek fişler (anında hazır, anomali dahil)."""
    try:
        n = await run_in_threadpool(sample_receipts.create_demo_data, user.id)
    except Exception:
        logger.exception("Demo verisi oluşturulamadı")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Demo verisi oluşturulamadı")
    return {"created": n}


@router.post("/demo/ocr-sample", response_model=UploadAccepted, status_code=status.HTTP_202_ACCEPTED)
async def demo_ocr_sample(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Demo Modu 2: Üretilmiş örnek fiş görüntüsünü GERÇEK hattan (MinIO → Celery → OCR → LLM) geçirir."""
    idx = random.randrange(len(sample_receipts.SAMPLES))
    data = await run_in_threadpool(sample_receipts.render_sample_receipt, idx)
    receipt = await _create_and_enqueue(db, user, data, f"ornek-fis-{idx + 1}.png", "image/png")
    return UploadAccepted(id=receipt.id, status=receipt.status)


@router.get("", response_model=List[ReceiptOut])
async def list_receipts(limit: int = 50, offset: int = 0, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    limit = max(1, min(limit, 200))
    rows = await db.execute(
        select(Receipt).where(Receipt.user_id == user.id)
        .order_by(Receipt.created_at.desc()).limit(limit).offset(max(offset, 0))
    )
    return rows.scalars().all()


@router.get("/{receipt_id}", response_model=ReceiptOut)
async def get_receipt(receipt_id: uuid.UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    receipt = await db.get(Receipt, receipt_id)
    if not receipt or receipt.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Fiş bulunamadı")
    return receipt


@router.delete("/{receipt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_receipt(receipt_id: uuid.UUID, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    receipt = await db.get(Receipt, receipt_id)
    if not receipt or receipt.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Fiş bulunamadı")
    key = receipt.file_key
    await db.delete(receipt)
    await db.commit()
    await run_in_threadpool(s3.delete_object, key if receipt.content_type != "demo" else None)

import logging

from app.services.receipt_service import process_receipt
from app.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="process_receipt_task")
def process_receipt_task(receipt_id: str) -> None:
    """Hata durumunda fisi FAILED yapar (process_receipt icinde yakalanir)."""
    logger.info("Görev başladı: %s", receipt_id)
    process_receipt(receipt_id)

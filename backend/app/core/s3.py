import logging
from typing import Optional

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.core.config import settings

logger = logging.getLogger(__name__)
_client = None


def get_s3():
    global _client
    if _client is None:
        scheme = "https" if settings.MINIO_SECURE else "http"
        _client = boto3.client(
            "s3",
            endpoint_url=f"{scheme}://{settings.MINIO_ENDPOINT}",
            aws_access_key_id=settings.MINIO_ACCESS_KEY,
            aws_secret_access_key=settings.MINIO_SECRET_KEY,
            config=Config(signature_version="s3v4"),
            region_name="us-east-1",
        )
    return _client


def ensure_bucket() -> None:
    s3 = get_s3()
    try:
        s3.head_bucket(Bucket=settings.MINIO_BUCKET)
    except ClientError:
        s3.create_bucket(Bucket=settings.MINIO_BUCKET)
        logger.info("MinIO bucket olusturuldu: %s", settings.MINIO_BUCKET)


def upload_bytes(key: str, data: bytes, content_type: str) -> None:
    get_s3().put_object(Bucket=settings.MINIO_BUCKET, Key=key, Body=data, ContentType=content_type)


def download_bytes(key: str) -> bytes:
    return get_s3().get_object(Bucket=settings.MINIO_BUCKET, Key=key)["Body"].read()


def delete_object(key: Optional[str]) -> None:
    if not key:
        return
    try:
        get_s3().delete_object(Bucket=settings.MINIO_BUCKET, Key=key)
    except ClientError:
        logger.warning("Obje silinemedi: %s", key)

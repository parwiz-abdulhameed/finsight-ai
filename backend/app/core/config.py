from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "FinSight AI"
    DATABASE_URL: str = "postgresql+asyncpg://finsight:finsight@localhost:5432/finsight"
    SYNC_DATABASE_URL: str = "postgresql+psycopg2://finsight:finsight@localhost:5432/finsight"
    REDIS_URL: str = "redis://localhost:6379/0"

    JWT_SECRET: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_MINUTES: int = 30
    REFRESH_TOKEN_DAYS: int = 7

    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "receipts"
    MINIO_SECURE: bool = False

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBED_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIM: int = 768

    OCR_LANG: str = "latin"
    MAX_UPLOAD_MB: int = 10
    CORS_ORIGINS: str = "http://localhost:3000"

    ANOMALY_THRESHOLD: float = 1.5  # ortalamanin %50 uzeri
    ANOMALY_MIN_SAMPLES: int = 2


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

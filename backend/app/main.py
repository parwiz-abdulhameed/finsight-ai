import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import analytics, auth, chat, receipts
from app.core import s3
from app.core.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("finsight")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await run_in_threadpool(s3.ensure_bucket)
    except Exception:
        logger.exception("MinIO bucket kontrolü başarısız (yüklemeler çalışmayabilir)")
    yield


app = FastAPI(title=settings.APP_NAME, version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

for r in (auth.router, receipts.router, analytics.router, chat.router):
    app.include_router(r, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok"}

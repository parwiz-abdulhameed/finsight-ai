import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas import ChatRequest, ChatResponse
from app.services import rag_service

router = APIRouter(prefix="/chat", tags=["chat"])
logger = logging.getLogger(__name__)


@router.post("", response_model=ChatResponse)
async def chat(body: ChatRequest, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    try:
        return await rag_service.answer_question(db, user.id, body.question.strip())
    except Exception:
        logger.exception("Chat hatası")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Soru yanıtlanırken bir hata oluştu")

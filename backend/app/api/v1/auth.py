import logging
import uuid

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import (create_access_token, create_refresh_token, decode_token, hash_password, verify_password)
from app.models import User
from app.schemas import LoginRequest, RefreshRequest, RegisterRequest, TokenPair, UserOut
from fastapi.concurrency import run_in_threadpool

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)


def _pair(user_id: uuid.UUID) -> TokenPair:
    return TokenPair(access_token=create_access_token(str(user_id)), refresh_token=create_refresh_token(str(user_id)))


@router.post("/register", response_model=TokenPair, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    email = body.email.lower()
    if (await db.execute(select(User).where(User.email == email))).scalar_one_or_none():
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu e-posta ile zaten bir hesap var")
    hashed = await run_in_threadpool(hash_password, body.password)
    user = User(email=email, full_name=body.full_name, hashed_password=hashed)
    db.add(user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Bu e-posta ile zaten bir hesap var")
    logger.info("Yeni kullanıcı: %s", email)
    return _pair(user.id)


@router.post("/login", response_model=TokenPair)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    user = (await db.execute(select(User).where(User.email == body.email.lower()))).scalar_one_or_none()
    ok = user and await run_in_threadpool(verify_password, body.password, user.hashed_password)
    if not ok or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "E-posta veya şifre hatalı")
    return _pair(user.id)


@router.post("/refresh", response_model=TokenPair)
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        uid = uuid.UUID(decode_token(body.refresh_token, "refresh"))
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Oturum yenilenemedi, tekrar giriş yap")
    user = await db.get(User, uid)
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Kullanıcı bulunamadı")
    return _pair(user.id)


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)):
    return user

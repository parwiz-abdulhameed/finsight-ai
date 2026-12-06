import uuid

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_token
from app.models import User

bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer), db: AsyncSession = Depends(get_db)
) -> User:
    err = HTTPException(status.HTTP_401_UNAUTHORIZED, "Geçersiz veya süresi dolmuş oturum", headers={"WWW-Authenticate": "Bearer"})
    if creds is None:
        raise err
    try:
        user_id = uuid.UUID(decode_token(creds.credentials, "access"))
    except (jwt.PyJWTError, ValueError):
        raise err
    user = await db.get(User, user_id)
    if not user or not user.is_active:
        raise err
    return user

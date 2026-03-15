import jwt
from jwt.exceptions import InvalidTokenError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from typing import Annotated
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from security import decode_access_token
import models

# 'OAuth2PasswordBearer' needs 'form_data' not 'JSON' data.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/users/token")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> models.User:
    credential_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = decode_access_token(token)
        user_id: str = payload.get("sub")

        if user_id is None:
            raise credential_exception
    except InvalidTokenError:
        raise credential_exception

    result = await db.execute(
        select(models.User)
        .options(selectinload(models.User.warehouses))
        .where(models.User.id == int(user_id))
    )
    user = result.scalars().first()

    if user is None:
        raise credential_exception

    return user

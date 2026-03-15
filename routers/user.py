from fastapi import APIRouter, Depends, HTTPException, status
from typing import Annotated
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from schemas import UserCreate, UserResponse, TokenResponse, UserLogin
from fastapi.security import OAuth2PasswordRequestForm

from security import hash_password, verify_password, create_access_token
from dependencies import get_current_user
from database import get_db
import models


router = APIRouter()
protected_router = APIRouter(dependencies=[Depends(get_current_user)])


@router.post("/", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(user: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(
        select(models.User).where(func.lower(models.User.email) == user.email.lower())
    )
    existing_user = result.scalars().first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="This email already exists."
        )

    new_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hash_password(user.password),
        role=user.role,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)

    result = await db.execute(
        select(models.User)
        .options(selectinload(models.User.warehouses))
        .where(models.User.id == new_user.id)
    )
    new_user = result.scalars().first()

    access_token = create_access_token(
        data={"sub": str(new_user.id), "role": new_user.role.value}
    )

    return TokenResponse(
        access_token=access_token,
        token_type="Bearer",
        user=UserResponse.model_validate(new_user),
    )


# fetch user...
@protected_router.get("/me", response_model=UserResponse)
async def get_user(
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return current_user


# this api is created because, in 'fastapi docs', we have 'authorise' button in right-side, and that only accepts the form-data, not JSON data.
# that is the reason, we need to build this api...
@router.post("/token")
async def login_for_docs(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(models.User).where(
            func.lower(models.User.email) == form_data.username.lower()
        )
    )
    db_user = result.scalars().first()

    if not db_user or not verify_password(form_data.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    access_token = create_access_token(
        data={"sub": str(db_user.id), "role": db_user.role.value}
    )

    return {"access_token": access_token, "token_type": "Bearer"}


# user login API...
@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login(user: UserLogin, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(
        select(models.User).where(func.lower(models.User.email) == user.email.lower())
    )
    db_user = result.scalars().first()

    if not db_user or not verify_password(
        plain_password=user.password, hashed_password=db_user.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    result = await db.execute(
        select(models.User)
        .options(selectinload(models.User.warehouses))
        .where(models.User.id == db_user.id)
    )
    db_user = result.scalars().first()

    access_token = create_access_token(
        data={"sub": str(db_user.id), "role": db_user.role.value}
    )

    return TokenResponse(
        access_token=access_token,
        token_type="Bearer",
        user=UserResponse.model_validate(db_user),
    )


@protected_router.delete("/delete/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorised to delete the user.",
        )

    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )
    await db.delete(user)
    await db.commit()

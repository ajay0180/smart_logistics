from typing import Annotated
from fastapi import APIRouter, HTTPException, Depends, status
from database import get_db
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import get_current_user
import models
from schemas import ItemResponse, CreateItem, ItemUpdate


router = APIRouter(dependencies=[Depends(get_current_user)])


# create an item...
@router.post(
    "/{warehouse_id}",
    response_model=ItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_item(
    item: CreateItem, warehouse_id: int, db: Annotated[AsyncSession, Depends(get_db)]
):
    new_item = models.Item(
        name=item.name, weight=item.weight, count=item.count, warehouse_id=warehouse_id
    )
    db.add(new_item)
    await db.commit()
    await db.refresh(new_item)
    return new_item


# get item...
@router.get("/{item_id}", response_model=ItemResponse, status_code=status.HTTP_200_OK)
async def get_item(item_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Item).where(models.Item.id == item_id))
    item = result.scalars().first()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item not found."
        )

    return item


# used to update the item data...
@router.patch(
    "/update/{item_id}", response_model=ItemResponse, status_code=status.HTTP_200_OK
)
async def update_item(
    item_id: int, itemData: ItemUpdate, db: Annotated[AsyncSession, Depends(get_db)]
):
    result = await db.execute(select(models.Item).where(models.Item.id == item_id))
    item = result.scalars().first()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item not found."
        )

    if itemData.name is not None:
        item.name = itemData.name
    if itemData.weight is not None:
        item.weight = itemData.weight
    if itemData.count is not None:
        item.count = itemData.count

    await db.commit()
    await db.refresh(item)
    return item


# deletes the item from db...
@router.delete("/delete/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(item_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Item).where(models.Item.id == item_id))
    item = result.scalars().first()

    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item not found."
        )

    await db.delete(item)
    await db.commit()

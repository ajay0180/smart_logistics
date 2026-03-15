from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from schemas import (
    WarehouseUpdate,
    CreateWarehouse,
    WarehouseResponse,
    ItemResponse,
)

from dependencies import get_current_user
from database import get_db
import models


router = APIRouter(dependencies=[Depends(get_current_user)])


# create warehouse...
@router.post(
    "/",
    response_model=WarehouseResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_warehouse(
    warehouse: CreateWarehouse,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    new_warehouse = models.Warehouse(
        name=warehouse.name,
        location_city=warehouse.location_city,
        capacity=warehouse.capacity,
        owner_id=current_user.id,
    )
    db.add(new_warehouse)
    await db.commit()
    await db.refresh(new_warehouse)
    result = await db.execute(
        select(models.Warehouse)
        .options(selectinload(models.Warehouse.owner))
        .where(models.Warehouse.id == new_warehouse.id)
    )
    return result.scalars().first()


# used to fetch the warehouse information...
@router.get(
    "/{warehouse_id}",
    response_model=WarehouseResponse,
    status_code=status.HTTP_200_OK,
)
async def get_warehouse_info(
    warehouse_id: int, db: Annotated[AsyncSession, Depends(get_db)]
):
    result = await db.execute(
        select(models.Warehouse)
        .options(selectinload(models.Warehouse.owner))
        .where(models.Warehouse.id == warehouse_id)
    )
    warehouse = result.scalars().first()

    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse not found."
        )
    return warehouse


# used to delete the warehouse...
@router.delete("/{warehouse_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_warehouse(
    warehouse_id: int,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(models.Warehouse).where(models.Warehouse.id == warehouse_id)
    )
    warehouse = result.scalars().first()

    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse not found."
        )
    if (
        warehouse.owner_id != current_user.id
        and current_user.role != models.UserRole.admin
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to delete this warehouse.",
        )

    await db.delete(warehouse)
    await db.commit()


# used to update the warehouse metadata...
@router.patch(
    "/{warehouse_id}",
    response_model=WarehouseResponse,
    status_code=status.HTTP_200_OK,
)
async def update_warehouse(
    warehouse_id: int,
    warehouse_data: WarehouseUpdate,
    current_user: Annotated[models.User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(models.Warehouse)
        .options(selectinload(models.Warehouse.owner))
        .where(models.Warehouse.id == warehouse_id)
    )
    warehouse = result.scalars().first()

    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Warehouse not found."
        )
    if (
        warehouse.owner_id != current_user.id
        and current_user.role != models.UserRole.admin
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to update this warehouse.",
        )

    if warehouse_data.name is not None:
        warehouse.name = warehouse_data.name
    if warehouse_data.location_city is not None:
        warehouse.location_city = warehouse_data.location_city
    if warehouse_data.capacity is not None:
        warehouse.capacity = warehouse_data.capacity

    await db.commit()
    await db.refresh(warehouse)
    return warehouse


# used to fetch the inventory of the warehouse...
@router.get(
    "/{warehouse_id}/inventory",
    response_model=list[ItemResponse],
    status_code=status.HTTP_200_OK,
)
async def get_inventory(
    warehouse_id: int, db: Annotated[AsyncSession, Depends(get_db)]
):
    result = await db.execute(
        select(models.Item).where(models.Item.warehouse_id == warehouse_id)
    )
    items = result.scalars().all()
    return items

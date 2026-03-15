from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from dependencies import get_current_user
from database import get_db
import models
from schemas import ShipmentCreate, ShipmentResponse, ShipmentUpdate

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.post("/", response_model=ShipmentResponse, status_code=status.HTTP_201_CREATED)
async def create_shipment(
    shipment: ShipmentCreate, db: Annotated[AsyncSession, Depends(get_db)]
):
    item = await db.execute(
        select(models.Item).where(models.Item.id == shipment.item_id)
    )
    if not item.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item not found."
        )

    # check if origin warehouse exists
    origin = await db.execute(
        select(models.Warehouse).where(models.Warehouse.id == shipment.origin_id)
    )
    if not origin.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Origin warehouse not found."
        )

    # check if origin warehouse exists
    destination = await db.execute(
        select(models.Warehouse).where(models.Warehouse.id == shipment.destination_id)
    )
    if not destination.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination warehouse not found.",
        )

    if shipment.origin_id == shipment.destination_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Origin and destination cannot be the same.",
        )

    new_shipment = models.Shipment(
        item_id=shipment.item_id,
        origin_id=shipment.origin_id,
        destination_id=shipment.destination_id,
        status=models.ShipmentStatus.pending,
    )

    db.add(new_shipment)
    await db.commit()
    await db.refresh(new_shipment)

    return new_shipment


# get all shipments...
@router.get("/", response_model=list[ShipmentResponse], status_code=status.HTTP_200_OK)
async def get_all_shipments(db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Shipment))
    return result.scalars().all()


@router.get(
    "/{shipment_id}", response_model=ShipmentResponse, status_code=status.HTTP_200_OK
)
async def get_shipment(shipment_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(
        select(models.Shipment).where(models.Shipment.id == shipment_id)
    )
    shipment = result.scalars().first()

    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found."
        )

    return shipment


# update shipment status...
@router.patch(
    "/{shipment_id}", response_model=ShipmentResponse, status_code=status.HTTP_200_OK
)
async def update_shipment_status(
    shipment_id: int,
    shipment_data: ShipmentUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(models.Shipment).where(models.Shipment.id == shipment_id)
    )
    shipment = result.scalars().first()

    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found."
        )
    if (
        shipment_data.status is models.ShipmentStatus.in_transit
        or shipment_data.status is models.ShipmentStatus.pending
        and shipment.status == models.ShipmentStatus.delivered
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Can't undo delivered status.",
        )

    if shipment_data.status == models.ShipmentStatus.delivered:
        item_result = await db.execute(
            select(models.Item).where(models.Item.id == shipment.item_id)
        )
        item = item_result.scalars().first()
        if item:
            item.warehouse_id = shipment.destination_id

    shipment.status = shipment_data.status
    await db.commit()
    await db.refresh(shipment)
    return shipment


# delete a shipment...
@router.delete("/{shipment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_shipment(
    shipment_id: int, db: Annotated[AsyncSession, Depends(get_db)]
):
    result = await db.execute(
        select(models.Shipment).where(models.Shipment.id == shipment_id)
    )
    shipment = result.scalars().first()

    if not shipment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Shipment not found."
        )

    # can only delete pending shipments
    if shipment.status != models.ShipmentStatus.pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending shipments can be deleted.",
        )

    await db.delete(shipment)
    await db.commit()

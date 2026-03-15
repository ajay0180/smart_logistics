from pydantic import BaseModel, ConfigDict, Field, EmailStr
from models import UserRole, ShipmentStatus
from datetime import datetime


# user models...
class UserLogin(BaseModel):
    email: EmailStr = Field(max_length=100)
    password: str = Field(min_length=8, max_length=50)


class UserBase(BaseModel):
    username: str = Field(min_length=1, max_length=60)
    email: EmailStr = Field(max_length=100)


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=50)
    role: UserRole = Field(default=UserRole.viewer)


class UserResponse(UserBase):
    id: int
    role: UserRole
    warehouses: list["WarehouseResponse"]

    model_config = ConfigDict(from_attributes=True)


class WarehouseBase(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    location_city: str = Field(min_length=1, max_length=50)
    capacity: int


class CreateWarehouse(WarehouseBase):
    pass


class WarehouseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    location_city: str | None = Field(default=None, min_length=1, max_length=50)
    capacity: int | None = Field(default=None, gt=0)


class WarehouseResponse(WarehouseBase):
    owner: UserBase
    id: int

    model_config = ConfigDict(from_attributes=True)


class CreateItem(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    weight: int = Field(gt=0)
    count: int = Field(gt=0)


class ItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    weight: int | None = Field(default=None, gt=0)
    count: int | None = Field(default=None, gt=0)


class ItemResponse(CreateItem):
    id: int
    warehouse_id: int

    model_config = ConfigDict(from_attributes=True)


class ShipmentCreate(BaseModel):
    item_id: int
    origin_id: int
    destination_id: int


class ShipmentUpdate(BaseModel):
    status: ShipmentStatus


class ShipmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    origin_id: int
    destination_id: int
    status: ShipmentStatus
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    user: UserResponse

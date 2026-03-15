from contextlib import asynccontextmanager
from fastapi import FastAPI
from routers import user, warehouse, item, shipment

from database import Base, engine


@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        print("Database connected successfully!")
    yield
    await engine.dispose()
    print("Database disconnected.")


app = FastAPI(lifespan=lifespan)


# create user..
app.include_router(user.router, prefix="/api/users", tags=["users"])
app.include_router(user.protected_router, prefix="/api/users", tags=["users"])


app.include_router(warehouse.router, prefix="/api/warehouse", tags=["warehouses"])
app.include_router(item.router, prefix="/api/item", tags=["items"])
app.include_router(shipment.router, prefix="/api/shipment", tags=["shipment"])

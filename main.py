from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from db.db import close_db
from dependencies import get_http_client
from exceptions import DeliveryServiceError, handle_delivery_service_error
from routers import api_router

app = FastAPI(
    title="delivery-service",
    description="Logistics context: cargos, transport vehicles, delivery reports",
    version="1.0.0",
)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    yield
    await get_http_client().aclose()
    await close_db()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(DeliveryServiceError, handle_delivery_service_error)
app.include_router(api_router)


if __name__ == "__main__":
    settings = get_settings()
    uvicorn.run(app, host=settings.service_host, port=settings.service_port)

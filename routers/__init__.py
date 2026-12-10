from fastapi import APIRouter

from routers.cargo import router as cargo_router
from routers.health import router as health_router
from routers.internal import router as internal_router
from routers.reports import router as reports_router
from routers.transport_vehicles import router as transport_vehicles_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(cargo_router)
api_router.include_router(transport_vehicles_router)
api_router.include_router(reports_router)
api_router.include_router(internal_router)

__all__ = ["api_router"]

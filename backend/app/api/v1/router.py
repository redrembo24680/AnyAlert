from fastapi import APIRouter

from app.api.v1.endpoints.admin import router as admin_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.telegram import router as telegram_router
from app.api.v1.endpoints.trackers import router as trackers_router
from app.api.v1.endpoints.users import router as users_router
from app.api.v1.endpoints.webhooks import router as webhooks_router

api_router = APIRouter()
api_router.include_router(auth_router, tags=["auth"])
api_router.include_router(health_router, tags=["health"])
api_router.include_router(trackers_router, prefix="/trackers", tags=["trackers"])
api_router.include_router(webhooks_router, prefix="/webhooks", tags=["webhooks"])
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(telegram_router, tags=["telegram"])
api_router.include_router(admin_router, prefix="/admin", tags=["admin"])

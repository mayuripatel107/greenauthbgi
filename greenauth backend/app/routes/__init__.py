from fastapi import APIRouter

from app.routes.auth_routes import router as auth_router
from app.routes.blockchain import router as blockchain_router
from app.routes.health import router as health_router
from app.routes.solar import router as solar_router
from app.routes.users import router as users_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router, prefix="/auth")
api_router.include_router(users_router, prefix="/users")
api_router.include_router(blockchain_router, prefix="/blockchain")
api_router.include_router(solar_router, prefix="/solar")

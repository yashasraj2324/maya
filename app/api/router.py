from fastapi import APIRouter
from app.api.v1 import chat
from app.api.v1 import health, auth

api_router = APIRouter()

api_router.include_router(
    health.router,
    tags=["Health"]
)
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["Authentication"],
)


api_router.include_router(
    chat.router,
    tags=["Chat"],
)
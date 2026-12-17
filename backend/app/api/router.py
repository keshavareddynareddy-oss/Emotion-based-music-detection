from fastapi import APIRouter
from app.api.endpoints import auth, emotion, music, user, camera

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(emotion.router, prefix="/emotion", tags=["emotion"])
api_router.include_router(music.router, prefix="/music", tags=["music"])
api_router.include_router(user.router, prefix="/user", tags=["user"])
api_router.include_router(camera.router, prefix="/camera", tags=["camera"])
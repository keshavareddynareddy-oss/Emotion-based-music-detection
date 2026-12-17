from fastapi import APIRouter

from app.schemas.music_schema import MusicRecommendationResponse
from app.services.music_service import list_supported_emotions, suggest_music

router = APIRouter()


@router.get("/emotions")
def get_supported_emotions():
    return {"emotions": list_supported_emotions()}


@router.get("/{emotion}", response_model=MusicRecommendationResponse)
def get_music(emotion: str):
    return suggest_music(emotion)

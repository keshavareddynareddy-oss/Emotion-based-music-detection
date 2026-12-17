from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.dependencies import get_optional_current_user
from app.db.database import get_db
from app.models.history_model import History
from app.models.user_model import User
from app.schemas.emotion_schema import EmotionResponse
from app.services.emotion_service import detect_emotion
from app.services.music_service import suggest_music

router = APIRouter()


@router.post("/", response_model=EmotionResponse)
async def analyze_emotion(file: UploadFile = File(...)):
    result = await detect_emotion(file)
    return EmotionResponse(**result)


@router.post("/suggest")
async def analyze_and_suggest_music(
    file: UploadFile = File(...),
    save_history: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    emotion_result = await detect_emotion(file)
    music_result = suggest_music(emotion_result["emotion"])

    if save_history and current_user and emotion_result.get("face_detected"):
        top_track = music_result["tracks"][0] if music_result.get("tracks") else None
        entry = History(
            user_id=current_user.id,
            emotion=emotion_result["emotion"],
            confidence=emotion_result["confidence"],
            track_id=top_track["track_id"] if top_track else None,
            track_name=top_track["track_name"] if top_track else None,
            artist=top_track["artist"] if top_track else None,
            track_url=top_track["url"] if top_track else None,
            source=music_result.get("source", "curated"),
        )
        db.add(entry)
        db.commit()

    return {
        "analysis": emotion_result,
        "recommendations": music_result,
    }

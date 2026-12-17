from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.db.database import get_db
from app.models.history_model import History
from app.models.user_model import User
from app.schemas.music_schema import (
    HistoryCreateRequest,
    HistoryEntryResponse,
    UserProfileResponse,
)
from app.services.music_service import normalize_emotion

router = APIRouter()


@router.get("/profile", response_model=UserProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    history_items = (
        db.query(History)
        .filter(History.user_id == current_user.id)
        .order_by(History.created_at.desc(), History.id.desc())
        .limit(50)
        .all()
    )
    return UserProfileResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        created_at=current_user.created_at,
        history=history_items,
    )


@router.post("/history", response_model=HistoryEntryResponse, status_code=status.HTTP_201_CREATED)
def add_history_entry(
    payload: HistoryCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = History(
        user_id=current_user.id,
        emotion=normalize_emotion(payload.emotion),
        confidence=payload.confidence,
        track_id=payload.track_id,
        track_name=payload.track_name,
        artist=payload.artist,
        track_url=payload.track_url,
        source=payload.source or "curated",
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/history/{history_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_history_entry(
    history_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entry = (
        db.query(History)
        .filter(History.id == history_id, History.user_id == current_user.id)
        .first()
    )
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="History entry not found",
        )
    db.delete(entry)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/history", status_code=status.HTTP_204_NO_CONTENT)
def clear_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(History).filter(History.user_id == current_user.id).delete()
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

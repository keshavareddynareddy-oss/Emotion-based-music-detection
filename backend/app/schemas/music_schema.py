from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class MusicSuggestion(BaseModel):
    track_id: str
    track_name: str
    artist: str
    album: Optional[str] = None
    genre: Optional[str] = None
    duration_ms: Optional[int] = None
    preview_url: Optional[str] = None
    url: str
    embed_url: Optional[str] = None
    album_art: Optional[str] = None
    source: str = "curated"


class MusicPlaylist(BaseModel):
    playlist_id: str
    name: str
    description: str
    url: str
    embed_url: str
    source: str = "curated"


class MusicRecommendationResponse(BaseModel):
    emotion: str
    mood_description: str
    source: str
    playlist: MusicPlaylist
    tracks: list[MusicSuggestion]


class HistoryCreateRequest(BaseModel):
    emotion: str
    confidence: float = 0.0
    track_id: Optional[str] = None
    track_name: Optional[str] = None
    artist: Optional[str] = None
    track_url: Optional[str] = None
    source: str = "curated"


class HistoryEntryResponse(BaseModel):
    id: int
    emotion: str
    confidence: float
    track_id: Optional[str] = None
    track_name: Optional[str] = None
    artist: Optional[str] = None
    track_url: Optional[str] = None
    source: str
    created_at: datetime

    model_config = {"from_attributes": True}


class UserProfileResponse(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    created_at: datetime
    history: list[HistoryEntryResponse]

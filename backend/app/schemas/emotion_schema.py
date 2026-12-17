from typing import Optional
from pydantic import BaseModel


class FaceBox(BaseModel):
    x: int
    y: int
    w: int
    h: int


class EmotionResponse(BaseModel):
    emotion: str
    confidence: float
    scores: dict[str, float]
    face_detected: bool
    face_box: Optional[FaceBox] = None
    message: Optional[str] = None

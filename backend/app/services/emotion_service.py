from functools import lru_cache
from typing import Any, Optional

import cv2
import numpy as np
import onnxruntime as ort
from fastapi import HTTPException, UploadFile, status

from app.core.config import settings
from app.utils.image_utils import decode_image_bytes, preprocess_face
from app.utils.logger import logger

FERPLUS_LABELS = [
    "neutral",
    "happy",
    "surprised",
    "sad",
    "angry",
    "disgusted",
    "fearful",
    "contempt",
]

CANONICAL_EMOTIONS = [
    "happy",
    "sad",
    "angry",
    "surprised",
    "fearful",
    "disgusted",
    "neutral",
]


@lru_cache(maxsize=1)
def _get_face_cascade() -> cv2.CascadeClassifier:
    cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    cascade = cv2.CascadeClassifier(cascade_path)
    if cascade.empty():
        raise RuntimeError(f"Failed to load Haar cascade from {cascade_path}")
    return cascade


@lru_cache(maxsize=1)
def _get_emotion_session() -> ort.InferenceSession:
    model_path = settings.MODEL_PATH
    if not model_path.exists():
        raise RuntimeError(
            f"Emotion ONNX model not found at {model_path}. "
            "Please download emotion-ferplus-8.onnx to backend/app/ml_models/."
        )
    return ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exp = np.exp(shifted)
    return exp / np.sum(exp)


def _detect_largest_face(gray: np.ndarray) -> Optional[tuple[int, int, int, int]]:
    cascade = _get_face_cascade()
    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.15,
        minNeighbors=5,
        minSize=(40, 40),
    )
    if len(faces) == 0:
        # Retry with slightly more permissive parameters for varied lighting/angles
        faces = cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=3,
            minSize=(30, 30),
        )
    if len(faces) == 0:
        return None
    x, y, w, h = max(faces, key=lambda rect: int(rect[2]) * int(rect[3]))
    return int(x), int(y), int(w), int(h)


def analyze_frame(frame: np.ndarray) -> dict[str, Any]:
    if frame is None or frame.size == 0:
        raise ValueError("Empty image frame")

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if frame.ndim == 3 else frame
    face_rect = _detect_largest_face(gray)

    if face_rect is None:
        scores = {emotion: (1.0 if emotion == "neutral" else 0.0) for emotion in CANONICAL_EMOTIONS}
        return {
            "emotion": "neutral",
            "confidence": 0.0,
            "scores": scores,
            "face_detected": False,
            "face_box": None,
            "message": "No face detected in the image. Please center your face with good lighting.",
        }

    x, y, w, h = face_rect
    face_roi = gray[y : y + h, x : x + w]
    input_tensor = preprocess_face(face_roi, size=(64, 64))

    session = _get_emotion_session()
    input_name = session.get_inputs()[0].name
    outputs = session.run(None, {input_name: input_tensor})
    logits = np.asarray(outputs[0]).reshape(-1)
    probs = _softmax(logits)

    raw_scores = dict(zip(FERPLUS_LABELS, probs.tolist()))
    # Merge contempt into disgusted so scores map cleanly to the 7 canonical emotions
    merged_scores: dict[str, float] = {
        "happy": float(raw_scores.get("happy", 0.0)),
        "sad": float(raw_scores.get("sad", 0.0)),
        "angry": float(raw_scores.get("angry", 0.0)),
        "surprised": float(raw_scores.get("surprised", 0.0)),
        "fearful": float(raw_scores.get("fearful", 0.0)),
        "disgusted": float(raw_scores.get("disgusted", 0.0)) + float(raw_scores.get("contempt", 0.0)),
        "neutral": float(raw_scores.get("neutral", 0.0)),
    }

    rounded_scores = {k: round(v, 4) for k, v in merged_scores.items()}
    top_emotion = max(merged_scores, key=merged_scores.get)
    confidence = round(float(merged_scores[top_emotion]), 4)

    return {
        "emotion": top_emotion,
        "confidence": confidence,
        "scores": rounded_scores,
        "face_detected": True,
        "face_box": {"x": x, "y": y, "w": w, "h": h},
        "message": None,
    }


async def detect_emotion(file: UploadFile) -> dict[str, Any]:
    contents = await file.read()
    img = decode_image_bytes(contents)
    if img is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or unsupported image file.",
        )

    try:
        return analyze_frame(img)
    except RuntimeError as exc:
        logger.error("Emotion detection runtime error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc

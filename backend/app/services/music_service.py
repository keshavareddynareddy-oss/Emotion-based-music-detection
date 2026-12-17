from typing import Any

from app.services.spotify_service import EMOTION_METADATA, get_tracks_for_emotion, normalize_emotion


def suggest_music(emotion: str) -> dict[str, Any]:
    return get_tracks_for_emotion(emotion)


def list_supported_emotions() -> list[dict[str, str]]:
    return [
        {"emotion": emotion, "mood_description": data["mood_description"]}
        for emotion, data in EMOTION_METADATA.items()
    ]


__all__ = ["suggest_music", "list_supported_emotions", "normalize_emotion"]

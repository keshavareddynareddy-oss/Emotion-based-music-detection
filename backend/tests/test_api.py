from unittest.mock import patch

import cv2
import numpy as np

from app.services.emotion_service import CANONICAL_EMOTIONS, analyze_frame


def _encode_png(image: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", image)
    assert ok
    return buf.tobytes()


def test_root_and_health(client):
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "Emotion-based Music Suggestion System" in root_resp.json()["message"]

    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "ok"


def test_auth_register_login_and_profile(client):
    # Profile requires authentication
    unauth = client.get("/api/user/profile")
    assert unauth.status_code == 401

    # Register new user
    reg = client.post(
        "/api/auth/register",
        json={"username": "alice", "password": "password123", "email": "alice@example.com"},
    )
    assert reg.status_code == 201
    reg_data = reg.json()
    assert reg_data["username"] == "alice"
    assert reg_data["token_type"] == "bearer"
    assert reg_data["access_token"]

    # Duplicate registration fails with 409
    dup = client.post(
        "/api/auth/register",
        json={"username": "alice", "password": "password123"},
    )
    assert dup.status_code == 409

    # Wrong password returns 401
    bad_login = client.post(
        "/api/auth/login",
        json={"username": "alice", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    # Valid login works
    login = client.post(
        "/api/auth/login",
        json={"username": "alice", "password": "password123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    # OAuth2 form endpoint works
    form_login = client.post(
        "/api/auth/token",
        data={"username": "alice", "password": "password123"},
    )
    assert form_login.status_code == 200

    # Profile returns authenticated user
    profile = client.get("/api/user/profile", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200
    profile_data = profile.json()
    assert profile_data["username"] == "alice"
    assert profile_data["email"] == "alice@example.com"
    assert profile_data["history"] == []


def test_music_endpoints(client):
    emotions_resp = client.get("/api/music/emotions")
    assert emotions_resp.status_code == 200
    names = [item["emotion"] for item in emotions_resp.json()["emotions"]]
    for expected in CANONICAL_EMOTIONS:
        assert expected in names

    happy_resp = client.get("/api/music/happy")
    assert happy_resp.status_code == 200
    happy_data = happy_resp.json()
    assert happy_data["emotion"] == "happy"
    assert len(happy_data["tracks"]) >= 3
    assert happy_data["playlist"]["playlist_id"]

    # Unknown emotion normalizes safely to neutral
    fallback_resp = client.get("/api/music/mystery_mood")
    assert fallback_resp.status_code == 200
    assert fallback_resp.json()["emotion"] == "neutral"


def test_emotion_endpoint_invalid_and_no_face(client):
    bad = client.post(
        "/api/emotion/",
        files={"file": ("not_an_image.txt", b"hello world", "text/plain")},
    )
    assert bad.status_code == 400

    blank = np.zeros((160, 160, 3), dtype=np.uint8)
    png_bytes = _encode_png(blank)
    resp = client.post(
        "/api/emotion/",
        files={"file": ("blank.png", png_bytes, "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["face_detected"] is False
    assert data["emotion"] == "neutral"
    assert set(data["scores"].keys()) == set(CANONICAL_EMOTIONS)


def test_emotion_onnx_inference_and_suggest_history(client):
    # Register user to verify authenticated history logging on /api/emotion/suggest
    reg = client.post(
        "/api/auth/register",
        json={"username": "bob", "password": "password123"},
    )
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create synthetic image and patch face locator to exercise the real ONNX model end-to-end
    synthetic = np.full((128, 128, 3), 128, dtype=np.uint8)
    png_bytes = _encode_png(synthetic)

    with patch("app.services.emotion_service._detect_largest_face", return_value=(16, 16, 96, 96)):
        direct = analyze_frame(synthetic)
        assert direct["face_detected"] is True
        assert direct["emotion"] in CANONICAL_EMOTIONS
        assert abs(sum(direct["scores"].values()) - 1.0) < 0.02

        suggest_resp = client.post(
            "/api/emotion/suggest",
            files={"file": ("face.png", png_bytes, "image/png")},
            headers=headers,
        )
        assert suggest_resp.status_code == 200
        body = suggest_resp.json()
        assert body["analysis"]["face_detected"] is True
        assert body["analysis"]["emotion"] in CANONICAL_EMOTIONS
        assert body["recommendations"]["emotion"] == body["analysis"]["emotion"]
        assert len(body["recommendations"]["tracks"]) >= 3

    # History was recorded automatically
    profile = client.get("/api/user/profile", headers=headers).json()
    assert len(profile["history"]) == 1
    entry_id = profile["history"][0]["id"]

    # Manual history creation + deletion
    created = client.post(
        "/api/user/history",
        json={
            "emotion": "sad",
            "confidence": 0.91,
            "track_id": "sad-1",
            "track_name": "Someone Like You",
            "artist": "Adele",
            "track_url": "https://open.spotify.com/search/Someone+Like+You",
            "source": "curated",
        },
        headers=headers,
    )
    assert created.status_code == 201
    created_id = created.json()["id"]

    del_one = client.delete(f"/api/user/history/{created_id}", headers=headers)
    assert del_one.status_code == 204

    del_all = client.delete("/api/user/history", headers=headers)
    assert del_all.status_code == 204

    after_clear = client.get("/api/user/profile", headers=headers).json()
    assert after_clear["history"] == []
    assert entry_id != created_id

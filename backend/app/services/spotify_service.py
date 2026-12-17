import base64
import time
from typing import Any, Optional
from urllib.parse import quote_plus

import requests

from app.core.config import settings
from app.utils.logger import logger

EMOTION_ALIASES = {
    "happy": "happy",
    "happiness": "happy",
    "joy": "happy",
    "sad": "sad",
    "sadness": "sad",
    "angry": "angry",
    "anger": "angry",
    "contempt": "angry",
    "surprised": "surprised",
    "surprise": "surprised",
    "fearful": "fearful",
    "fear": "fearful",
    "disgusted": "disgusted",
    "disgust": "disgusted",
    "neutral": "neutral",
    "calm": "neutral",
}

EMOTION_METADATA: dict[str, dict[str, Any]] = {
    "happy": {
        "mood_description": "Upbeat, energetic, and feel-good tracks to amplify your positive vibe.",
        "spotify_query": "feel good upbeat pop happy",
        "playlist": {
            "playlist_id": "37i9dQZF1DXdPec7aLTmlC",
            "name": "Happy Hits!",
            "description": "Hits to boost your mood and keep the energy high.",
        },
        "tracks": [
            {"track_id": "happy-1", "track_name": "Happy", "artist": "Pharrell Williams", "album": "G I R L", "genre": "Pop / Funk", "duration_ms": 232720},
            {"track_id": "happy-2", "track_name": "Can't Stop the Feeling!", "artist": "Justin Timberlake", "album": "Trolls", "genre": "Dance-Pop", "duration_ms": 236000},
            {"track_id": "happy-3", "track_name": "Levitating", "artist": "Dua Lipa", "album": "Future Nostalgia", "genre": "Disco-Pop", "duration_ms": 203064},
            {"track_id": "happy-4", "track_name": "Walking on Sunshine", "artist": "Katrina & The Waves", "album": "Walking on Sunshine", "genre": "Pop Rock", "duration_ms": 238733},
            {"track_id": "happy-5", "track_name": "Good as Hell", "artist": "Lizzo", "album": "Cuz I Love You", "genre": "Pop / Soul", "duration_ms": 159735},
            {"track_id": "happy-6", "track_name": "Sunroof", "artist": "Nicky Youre & dazy", "album": "Good Times Go", "genre": "Indie Pop", "duration_ms": 163025},
        ],
    },
    "sad": {
        "mood_description": "Gentle, reflective, and comforting songs for quiet or emotional moments.",
        "spotify_query": "melancholy acoustic chill sad",
        "playlist": {
            "playlist_id": "37i9dQZF1DWVrtsSlLKzro",
            "name": "Sad Beats",
            "description": "Warm, comforting melodies for reflective moments.",
        },
        "tracks": [
            {"track_id": "sad-1", "track_name": "Someone Like You", "artist": "Adele", "album": "21", "genre": "Soul / Ballad", "duration_ms": 285240},
            {"track_id": "sad-2", "track_name": "Fix You", "artist": "Coldplay", "album": "X&Y", "genre": "Alternative Rock", "duration_ms": 295533},
            {"track_id": "sad-3", "track_name": "Skinny Love", "artist": "Bon Iver", "album": "For Emma, Forever Ago", "genre": "Indie Folk", "duration_ms": 238533},
            {"track_id": "sad-4", "track_name": "The Night We Met", "artist": "Lord Huron", "album": "Strange Trails", "genre": "Indie Folk", "duration_ms": 208211},
            {"track_id": "sad-5", "track_name": "when the party's over", "artist": "Billie Eilish", "album": "When We All Fall Asleep", "genre": "Alt-Pop", "duration_ms": 196077},
            {"track_id": "sad-6", "track_name": "Vienna", "artist": "Billy Joel", "album": "The Stranger", "genre": "Soft Rock", "duration_ms": 214240},
        ],
    },
    "angry": {
        "mood_description": "High-intensity rock, hip-hop, and driving rhythms to channel strong energy.",
        "spotify_query": "intense rock workout energy",
        "playlist": {
            "playlist_id": "37i9dQZF1DWYxwmBaMqxsl",
            "name": "Adrenaline & Release",
            "description": "Heavy riffs and driving beats to burn off tension.",
        },
        "tracks": [
            {"track_id": "angry-1", "track_name": "In the End", "artist": "Linkin Park", "album": "Hybrid Theory", "genre": "Nu Metal / Rock", "duration_ms": 216880},
            {"track_id": "angry-2", "track_name": "Believer", "artist": "Imagine Dragons", "album": "Evolve", "genre": "Pop Rock", "duration_ms": 204346},
            {"track_id": "angry-3", "track_name": "Seven Nation Army", "artist": "The White Stripes", "album": "Elephant", "genre": "Garage Rock", "duration_ms": 231733},
            {"track_id": "angry-4", "track_name": "Killing in the Name", "artist": "Rage Against The Machine", "album": "Rage Against The Machine", "genre": "Alternative Metal", "duration_ms": 313666},
            {"track_id": "angry-5", "track_name": "Till I Collapse", "artist": "Eminem", "album": "The Eminem Show", "genre": "Hip-Hop", "duration_ms": 297786},
            {"track_id": "angry-6", "track_name": "Uprising", "artist": "Muse", "album": "The Resistance", "genre": "Alternative Rock", "duration_ms": 304840},
        ],
    },
    "surprised": {
        "mood_description": "Vibrant, eclectic, and unexpected grooves full of bright sonic twists.",
        "spotify_query": "electronic funky upbeat vibrant",
        "playlist": {
            "playlist_id": "37i9dQZF1DXcBWIGoYBM5M",
            "name": "Fresh & Electric",
            "description": "Dynamic beats and colorful rhythms to match the spark.",
        },
        "tracks": [
            {"track_id": "surprised-1", "track_name": "Electric Feel", "artist": "MGMT", "album": "Oracular Spectacular", "genre": "Synth-Pop", "duration_ms": 229640},
            {"track_id": "surprised-2", "track_name": "Blinding Lights", "artist": "The Weeknd", "album": "After Hours", "genre": "Synthwave", "duration_ms": 200040},
            {"track_id": "surprised-3", "track_name": "Get Lucky", "artist": "Daft Punk feat. Pharrell Williams", "album": "Random Access Memories", "genre": "Nu-Disco", "duration_ms": 248413},
            {"track_id": "surprised-4", "track_name": "Midnight City", "artist": "M83", "album": "Hurry Up, We're Dreaming", "genre": "Electronic", "duration_ms": 243960},
            {"track_id": "surprised-5", "track_name": "September", "artist": "Earth, Wind & Fire", "album": "The Best of Earth, Wind & Fire", "genre": "Funk / Soul", "duration_ms": 215093},
        ],
    },
    "fearful": {
        "mood_description": "Grounding, soothing ambient and acoustic textures to help you unwind and feel steady.",
        "spotify_query": "calming ambient peaceful piano",
        "playlist": {
            "playlist_id": "37i9dQZF1DX4sWSpwq3LiO",
            "name": "Peaceful Piano",
            "description": "Gentle piano and ambient melodies to restore calm.",
        },
        "tracks": [
            {"track_id": "fearful-1", "track_name": "Weightless", "artist": "Marconi Union", "album": "Weightless", "genre": "Ambient", "duration_ms": 489000},
            {"track_id": "fearful-2", "track_name": "Clair de Lune", "artist": "Claude Debussy", "album": "Suite bergamasque", "genre": "Classical Piano", "duration_ms": 302000},
            {"track_id": "fearful-3", "track_name": "Holocene", "artist": "Bon Iver", "album": "Bon Iver", "genre": "Indie Folk", "duration_ms": 336613},
            {"track_id": "fearful-4", "track_name": "River Flows in You", "artist": "Yiruma", "album": "First Love", "genre": "Contemporary Classical", "duration_ms": 189000},
            {"track_id": "fearful-5", "track_name": "Breathe Me", "artist": "Sia", "album": "Colour the Small One", "genre": "Downtempo", "duration_ms": 272800},
        ],
    },
    "disgusted": {
        "mood_description": "Crisp, cleansing indie and lo-fi grooves to reset your headspace.",
        "spotify_query": "fresh indie lo-fi chill reset",
        "playlist": {
            "playlist_id": "37i9dQZF1DX4WYpdgoIcn6",
            "name": "Chill Hits",
            "description": "Clean, crisp tracks for an instant mood reset.",
        },
        "tracks": [
            {"track_id": "disgusted-1", "track_name": "Dreams", "artist": "Fleetwood Mac", "album": "Rumours", "genre": "Soft Rock", "duration_ms": 257800},
            {"track_id": "disgusted-2", "track_name": "Feel Good Inc.", "artist": "Gorillaz", "album": "Demon Days", "genre": "Alternative Hip-Hop", "duration_ms": 221213},
            {"track_id": "disgusted-3", "track_name": "Redbone", "artist": "Childish Gambino", "album": "Awaken, My Love!", "genre": "Psychedelic Soul", "duration_ms": 326933},
            {"track_id": "disgusted-4", "track_name": "The Less I Know the Better", "artist": "Tame Impala", "album": "Currents", "genre": "Psychedelic Pop", "duration_ms": 216320},
            {"track_id": "disgusted-5", "track_name": "Put Your Records On", "artist": "Corinne Bailey Rae", "album": "Corinne Bailey Rae", "genre": "Neo-Soul", "duration_ms": 215360},
        ],
    },
    "neutral": {
        "mood_description": "Balanced lo-fi, jazz-hop, and smooth chill tracks for focus or everyday listening.",
        "spotify_query": "lofi chill beats focus jazz",
        "playlist": {
            "playlist_id": "37i9dQZF1DWWQRwui0ExPn",
            "name": "Lofi Beats",
            "description": "Smooth instrumental beats to focus, relax, and flow.",
        },
        "tracks": [
            {"track_id": "neutral-1", "track_name": "Sunflower", "artist": "Post Malone & Swae Lee", "album": "Spider-Man: Into the Spider-Verse", "genre": "Pop / Hip-Hop", "duration_ms": 158040},
            {"track_id": "neutral-2", "track_name": "Snowman", "artist": "WYS", "album": "1 Am. Study Session", "genre": "Lo-Fi Beats", "duration_ms": 195000},
            {"track_id": "neutral-3", "track_name": "Banana Pancakes", "artist": "Jack Johnson", "album": "In Between Dreams", "genre": "Acoustic Pop", "duration_ms": 191906},
            {"track_id": "neutral-4", "track_name": "Sunday Morning", "artist": "Maroon 5", "album": "Songs About Jane", "genre": "Pop / Soul", "duration_ms": 244506},
            {"track_id": "neutral-5", "track_name": "Come Away With Me", "artist": "Norah Jones", "album": "Come Away With Me", "genre": "Vocal Jazz", "duration_ms": 198160},
            {"track_id": "neutral-6", "track_name": "Luv(sic) pt3", "artist": "Nujabes feat. Shing02", "album": "Modal Soul", "genre": "Jazz-Hop", "duration_ms": 336000},
        ],
    },
}

_spotify_token_cache: dict[str, Any] = {"access_token": None, "expires_at": 0.0}


def normalize_emotion(emotion: str) -> str:
    cleaned = (emotion or "neutral").strip().lower()
    return EMOTION_ALIASES.get(cleaned, "neutral")


def _has_valid_spotify_credentials() -> bool:
    cid = (settings.SPOTIFY_CLIENT_ID or "").strip()
    csecret = (settings.SPOTIFY_CLIENT_SECRET or "").strip()
    if not cid or not csecret:
        return False
    if cid.startswith("your_") or csecret.startswith("your_"):
        return False
    return True


def _get_spotify_access_token() -> Optional[str]:
    now = time.time()
    if _spotify_token_cache["access_token"] and now < _spotify_token_cache["expires_at"] - 30:
        return _spotify_token_cache["access_token"]

    if not _has_valid_spotify_credentials():
        return None

    credentials = f"{settings.SPOTIFY_CLIENT_ID}:{settings.SPOTIFY_CLIENT_SECRET}".encode("utf-8")
    encoded = base64.b64encode(credentials).decode("utf-8")
    try:
        resp = requests.post(
            "https://accounts.spotify.com/api/token",
            data={"grant_type": "client_credentials"},
            headers={"Authorization": f"Basic {encoded}"},
            timeout=8,
        )
        resp.raise_for_status()
        payload = resp.json()
        token = payload.get("access_token")
        expires_in = int(payload.get("expires_in", 3600))
        if token:
            _spotify_token_cache["access_token"] = token
            _spotify_token_cache["expires_at"] = now + expires_in
            return token
    except requests.RequestException as exc:
        logger.warning("Spotify token request failed, using curated fallback: %s", exc)
    return None


def _fetch_from_spotify(emotion: str, query: str) -> Optional[dict[str, Any]]:
    token = _get_spotify_access_token()
    if not token:
        return None

    headers = {"Authorization": f"Bearer {token}"}
    try:
        track_resp = requests.get(
            "https://api.spotify.com/v1/search",
            params={"q": query, "type": "track,playlist", "limit": 8},
            headers=headers,
            timeout=8,
        )
        track_resp.raise_for_status()
        data = track_resp.json()

        raw_tracks = data.get("tracks", {}).get("items", [])
        raw_playlists = data.get("playlists", {}).get("items", [])
        if not raw_tracks:
            return None

        tracks = []
        for item in raw_tracks:
            if not item:
                continue
            track_id = item.get("id", "")
            artists = ", ".join(a.get("name", "") for a in item.get("artists", []) if a.get("name"))
            album = item.get("album", {})
            images = album.get("images", [])
            album_art = images[0].get("url") if images else None
            external_url = item.get("external_urls", {}).get("spotify") or f"https://open.spotify.com/track/{track_id}"
            tracks.append(
                {
                    "track_id": track_id,
                    "track_name": item.get("name", "Unknown Track"),
                    "artist": artists or "Unknown Artist",
                    "album": album.get("name"),
                    "genre": emotion.capitalize(),
                    "duration_ms": item.get("duration_ms"),
                    "preview_url": item.get("preview_url"),
                    "url": external_url,
                    "embed_url": f"https://open.spotify.com/embed/track/{track_id}" if track_id else None,
                    "album_art": album_art,
                    "source": "spotify",
                }
            )

        playlist_obj = None
        for pl in raw_playlists:
            if pl and pl.get("id"):
                pl_id = pl["id"]
                playlist_obj = {
                    "playlist_id": pl_id,
                    "name": pl.get("name", f"{emotion.capitalize()} Mix"),
                    "description": pl.get("description") or f"Spotify playlist curated for {emotion} mood.",
                    "url": pl.get("external_urls", {}).get("spotify") or f"https://open.spotify.com/playlist/{pl_id}",
                    "embed_url": f"https://open.spotify.com/embed/playlist/{pl_id}",
                    "source": "spotify",
                }
                break

        return {"tracks": tracks, "playlist": playlist_obj}
    except requests.RequestException as exc:
        logger.warning("Spotify search failed, falling back to curated catalog: %s", exc)
        return None


def _build_curated_response(emotion: str) -> dict[str, Any]:
    meta = EMOTION_METADATA[emotion]
    pl = meta["playlist"]
    playlist = {
        "playlist_id": pl["playlist_id"],
        "name": pl["name"],
        "description": pl["description"],
        "url": f"https://open.spotify.com/playlist/{pl['playlist_id']}",
        "embed_url": f"https://open.spotify.com/embed/playlist/{pl['playlist_id']}",
        "source": "curated",
    }

    tracks = []
    for t in meta["tracks"]:
        search_q = quote_plus(f"{t['track_name']} {t['artist']}")
        tracks.append(
            {
                "track_id": t["track_id"],
                "track_name": t["track_name"],
                "artist": t["artist"],
                "album": t.get("album"),
                "genre": t.get("genre"),
                "duration_ms": t.get("duration_ms"),
                "preview_url": None,
                "url": f"https://open.spotify.com/search/{search_q}",
                "embed_url": None,
                "album_art": None,
                "source": "curated",
            }
        )

    return {
        "emotion": emotion,
        "mood_description": meta["mood_description"],
        "source": "curated",
        "playlist": playlist,
        "tracks": tracks,
    }


def get_tracks_for_emotion(emotion: str) -> dict[str, Any]:
    normalized = normalize_emotion(emotion)
    meta = EMOTION_METADATA[normalized]

    spotify_result = _fetch_from_spotify(normalized, meta["spotify_query"])
    if spotify_result and spotify_result.get("tracks"):
        curated_fallback = _build_curated_response(normalized)
        playlist = spotify_result.get("playlist") or curated_fallback["playlist"]
        return {
            "emotion": normalized,
            "mood_description": meta["mood_description"],
            "source": "spotify",
            "playlist": playlist,
            "tracks": spotify_result["tracks"],
        }

    return _build_curated_response(normalized)

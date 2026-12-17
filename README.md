# MoodWave — Emotion-Based Music Suggestion System

Full-stack web application that detects facial emotions from live webcam frames or uploaded photos using OpenCV + ONNX Runtime (`emotion-ferplus-8.onnx`) and recommends matching music playlists and tracks via Spotify Web API (with a built-in curated catalog fallback).

## Project Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/endpoints/     # auth, emotion, music, user, camera routes
│   │   ├── core/              # config, JWT security, auth dependencies
│   │   ├── db/                # SQLAlchemy engine, session, init_db
│   │   ├── ml_models/         # emotion-ferplus-8.onnx
│   │   ├── models/            # User & History ORM models
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── services/          # emotion detection, Spotify + curated catalog, auth
│   │   └── main.py            # FastAPI entrypoint
│   ├── tests/                 # Pytest API & ONNX inference tests
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── api.js             # Backend API client
    │   ├── App.jsx            # Webcam, upload, mood explorer, player, history UI
    │   └── index.css          # Responsive dark studio theme
    └── vite.config.js
```

## Quick Start

### 1. Backend

```powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

- API docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

#### Optional Spotify Web API Integration
Edit `backend/.env` and set real Spotify Developer credentials:

```env
SPOTIFY_CLIENT_ID=your_real_client_id
SPOTIFY_CLIENT_SECRET=your_real_client_secret
```

When omitted or left as placeholders, the backend automatically serves a curated catalog and Spotify playlist embeds for all 7 emotions (`happy`, `sad`, `angry`, `surprised`, `fearful`, `disgusted`, `neutral`).

### 2. Frontend

```powershell
cd frontend
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api` and `/health` requests to `http://127.0.0.1:8000`.

### 3. Run Tests

```powershell
cd backend
.\venv\Scripts\python.exe -m pytest -v
```

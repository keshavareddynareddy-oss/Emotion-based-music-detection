import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Camera,
  CameraOff,
  Check,
  ExternalLink,
  History,
  LogIn,
  LogOut,
  Music,
  Pause,
  Play,
  RefreshCw,
  Sparkles,
  Trash2,
  Upload,
  User,
  X,
} from "lucide-react";
import {
  analyzeAndSuggest,
  clearUserHistory,
  deleteHistoryEntry,
  getHealth,
  getMusicForEmotion,
  getProfile,
  loginUser,
  registerUser,
  saveHistoryEntry,
} from "./api";

const EMOTIONS = [
  "happy",
  "sad",
  "angry",
  "surprised",
  "fearful",
  "disgusted",
  "neutral",
];

const EMOTION_THEMES = {
  happy: { color: "#fbbf24", soft: "rgba(251, 191, 36, 0.16)", label: "Happy" },
  sad: { color: "#60a5fa", soft: "rgba(96, 165, 250, 0.16)", label: "Sad" },
  angry: { color: "#f87171", soft: "rgba(248, 113, 113, 0.16)", label: "Angry" },
  surprised: { color: "#2dd4bf", soft: "rgba(45, 212, 191, 0.16)", label: "Surprised" },
  fearful: { color: "#a78bfa", soft: "rgba(167, 139, 250, 0.16)", label: "Fearful" },
  disgusted: { color: "#34d399", soft: "rgba(52, 211, 153, 0.16)", label: "Disgusted" },
  neutral: { color: "#38bdf8", soft: "rgba(56, 189, 248, 0.16)", label: "Neutral" },
};

function formatDuration(ms) {
  if (!ms) return "";
  const totalSec = Math.floor(ms / 1000);
  const mins = Math.floor(totalSec / 60);
  const secs = totalSec % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}

export default function App() {
  const [health, setHealth] = useState({ status: "checking", model_ready: false });
  const [inputMode, setInputMode] = useState("webcam"); // "webcam" | "upload"
  const [cameraActive, setCameraActive] = useState(false);
  const [autoScan, setAutoScan] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [warningMsg, setWarningMsg] = useState("");

  // Upload state
  const [uploadedFile, setUploadedFile] = useState(null);
  const [uploadPreviewUrl, setUploadPreviewUrl] = useState("");
  const [isDragging, setIsDragging] = useState(false);

  // Emotion & Music state
  const [activeEmotion, setActiveEmotion] = useState("happy");
  const [analysis, setAnalysis] = useState(null);
  const [recommendations, setRecommendations] = useState(null);
  const [loadingMusic, setLoadingMusic] = useState(false);
  const [showEmbed, setShowEmbed] = useState(false);

  // Audio preview playback
  const [playingTrackId, setPlayingTrackId] = useState(null);
  const audioRef = useRef(null);

  // Auth & History
  const [token, setToken] = useState(() => localStorage.getItem("moodwave_token") || "");
  const [profile, setProfile] = useState(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [authMode, setAuthMode] = useState("login"); // "login" | "register"
  const [authForm, setAuthForm] = useState({ username: "", password: "", email: "" });
  const [authError, setAuthError] = useState("");
  const [authSubmitting, setAuthSubmitting] = useState(false);
  const [savedTrackIds, setSavedTrackIds] = useState({});

  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const overlayCanvasRef = useRef(null);
  const uploadImgRef = useRef(null);
  const fileInputRef = useRef(null);

  const theme = useMemo(
    () => EMOTION_THEMES[activeEmotion] || EMOTION_THEMES.neutral,
    [activeEmotion]
  );

  // Sync CSS theme variables with current mood
  useEffect(() => {
    document.documentElement.style.setProperty("--accent", theme.color);
    document.documentElement.style.setProperty("--accent-soft", theme.soft);
  }, [theme]);

  const fetchMusic = useCallback(async (emotion) => {
    setLoadingMusic(true);
    try {
      const data = await getMusicForEmotion(emotion);
      setRecommendations(data);
      setActiveEmotion(data.emotion);
    } catch (err) {
      setErrorMsg(err.message || "Failed to load music recommendations");
    } finally {
      setLoadingMusic(false);
    }
  }, []);

  const refreshProfile = useCallback(async () => {
    if (!localStorage.getItem("moodwave_token")) {
      setProfile(null);
      return;
    }
    try {
      const data = await getProfile();
      setProfile(data);
    } catch {
      localStorage.removeItem("moodwave_token");
      setToken("");
      setProfile(null);
    }
  }, []);

  // Initial load
  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth({ status: "offline", model_ready: false }));
    fetchMusic("happy");
    refreshProfile();
  }, [fetchMusic, refreshProfile]);

  // Stop webcam helper
  const stopCamera = useCallback(() => {
    setAutoScan(false);
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
  }, []);

  const startCamera = useCallback(async () => {
    setErrorMsg("");
    setWarningMsg("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraActive(true);
    } catch (err) {
      setErrorMsg(
        err?.message
          ? `Camera access denied or unavailable: ${err.message}`
          : "Unable to access webcam. Please allow camera permissions or upload a photo."
      );
    }
  }, []);

  // Clean up camera on mode switch or unmount
  useEffect(() => {
    if (inputMode !== "webcam") {
      stopCamera();
    }
  }, [inputMode, stopCamera]);

  useEffect(() => stopCamera, [stopCamera]);

  // Draw face bounding box on overlay canvas
  const drawOverlayBox = useCallback(
    (box, emotionLabel, confidence, sourceWidth, sourceHeight, mirrored) => {
      const canvas = overlayCanvasRef.current;
      if (!canvas) return;
      const rect = canvas.getBoundingClientRect();
      canvas.width = rect.width || 640;
      canvas.height = rect.height || 480;
      const ctx = canvas.getContext("2d");
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      if (!box || !sourceWidth || !sourceHeight) return;

      const scaleX = canvas.width / sourceWidth;
      const scaleY = canvas.height / sourceHeight;
      const drawW = box.w * scaleX;
      const drawH = box.h * scaleY;
      const rawX = box.x * scaleX;
      const drawX = mirrored ? canvas.width - rawX - drawW : rawX;
      const drawY = box.y * scaleY;

      const color = (EMOTION_THEMES[emotionLabel] || EMOTION_THEMES.neutral).color;
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.5;
      ctx.strokeRect(drawX, drawY, drawW, drawH);

      const badgeText = `${emotionLabel.toUpperCase()} ${Math.round(confidence * 100)}%`;
      ctx.font = "600 13px Inter, sans-serif";
      const textWidth = ctx.measureText(badgeText).width;
      const badgeY = Math.max(24, drawY - 8);
      ctx.fillStyle = "rgba(11, 15, 23, 0.85)";
      ctx.fillRect(drawX, badgeY - 20, textWidth + 14, 22);
      ctx.fillStyle = color;
      ctx.fillText(badgeText, drawX + 7, badgeY - 5);
    },
    []
  );

  // Clear overlay when changing mode/file
  useEffect(() => {
    const canvas = overlayCanvasRef.current;
    if (canvas) {
      const ctx = canvas.getContext("2d");
      ctx?.clearRect(0, 0, canvas.width, canvas.height);
    }
  }, [inputMode, uploadPreviewUrl]);

  const captureAndAnalyze = useCallback(async () => {
    const video = videoRef.current;
    if (!video || !video.videoWidth || !video.videoHeight || isAnalyzing) return;

    setIsAnalyzing(true);
    setErrorMsg("");
    try {
      const offscreen = document.createElement("canvas");
      offscreen.width = video.videoWidth;
      offscreen.height = video.videoHeight;
      const ctx = offscreen.getContext("2d");
      ctx.drawImage(video, 0, 0, offscreen.width, offscreen.height);

      const blob = await new Promise((resolve) =>
        offscreen.toBlob(resolve, "image/jpeg", 0.9)
      );
      if (!blob) throw new Error("Failed to capture frame");

      const data = await analyzeAndSuggest(blob, "webcam.jpg", Boolean(token));
      setAnalysis(data.analysis);
      setRecommendations(data.recommendations);
      setActiveEmotion(data.analysis.emotion);

      if (!data.analysis.face_detected) {
        setWarningMsg(data.analysis.message || "No face detected in frame.");
        drawOverlayBox(null);
      } else {
        setWarningMsg("");
        drawOverlayBox(
          data.analysis.face_box,
          data.analysis.emotion,
          data.analysis.confidence,
          video.videoWidth,
          video.videoHeight,
          true
        );
        if (token) refreshProfile();
      }
    } catch (err) {
      setErrorMsg(err.message || "Failed to analyze webcam frame");
    } finally {
      setIsAnalyzing(false);
    }
  }, [drawOverlayBox, isAnalyzing, refreshProfile, token]);

  // Auto-scan interval
  useEffect(() => {
    if (!cameraActive || !autoScan) return undefined;
    const timer = setInterval(() => {
      captureAndAnalyze();
    }, 4000);
    return () => clearInterval(timer);
  }, [autoScan, cameraActive, captureAndAnalyze]);

  const handleSelectFile = (file) => {
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setErrorMsg("Please select a valid image file (PNG, JPG, WebP).");
      return;
    }
    setErrorMsg("");
    setWarningMsg("");
    setUploadedFile(file);
    if (uploadPreviewUrl) URL.revokeObjectURL(uploadPreviewUrl);
    setUploadPreviewUrl(URL.createObjectURL(file));
  };

  const handleAnalyzeUpload = async () => {
    if (!uploadedFile || isAnalyzing) return;
    setIsAnalyzing(true);
    setErrorMsg("");
    try {
      const data = await analyzeAndSuggest(uploadedFile, uploadedFile.name, Boolean(token));
      setAnalysis(data.analysis);
      setRecommendations(data.recommendations);
      setActiveEmotion(data.analysis.emotion);

      const img = uploadImgRef.current;
      if (!data.analysis.face_detected) {
        setWarningMsg(data.analysis.message || "No face detected in this photo.");
        drawOverlayBox(null);
      } else {
        setWarningMsg("");
        drawOverlayBox(
          data.analysis.face_box,
          data.analysis.emotion,
          data.analysis.confidence,
          img?.naturalWidth || 0,
          img?.naturalHeight || 0,
          false
        );
        if (token) refreshProfile();
      }
    } catch (err) {
      setErrorMsg(err.message || "Emotion analysis failed");
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleTogglePreview = (track) => {
    if (!track.preview_url) return;
    if (playingTrackId === track.track_id) {
      audioRef.current?.pause();
      setPlayingTrackId(null);
      return;
    }
    if (audioRef.current) {
      audioRef.current.src = track.preview_url;
      audioRef.current.play().catch(() => {});
      setPlayingTrackId(track.track_id);
    }
  };

  const handleSaveTrack = async (track) => {
    if (!token) {
      setAuthModalOpen(true);
      return;
    }
    try {
      await saveHistoryEntry({
        emotion: activeEmotion,
        confidence: analysis?.confidence || 1.0,
        track_id: track.track_id,
        track_name: track.track_name,
        artist: track.artist,
        track_url: track.url,
        source: track.source || "curated",
      });
      setSavedTrackIds((prev) => ({ ...prev, [track.track_id]: true }));
      refreshProfile();
    } catch (err) {
      setErrorMsg(err.message || "Could not save track");
    }
  };

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setAuthError("");
    setAuthSubmitting(true);
    try {
      const fn = authMode === "register" ? registerUser : loginUser;
      const res = await fn(authForm);
      localStorage.setItem("moodwave_token", res.access_token);
      setToken(res.access_token);
      setAuthModalOpen(false);
      setAuthForm({ username: "", password: "", email: "" });
      await refreshProfile();
    } catch (err) {
      setAuthError(err.message || "Authentication failed");
    } finally {
      setAuthSubmitting(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("moodwave_token");
    setToken("");
    setProfile(null);
  };

  const sortedScores = useMemo(() => {
    if (!analysis?.scores) return [];
    return Object.entries(analysis.scores).sort((a, b) => b[1] - a[1]);
  }, [analysis]);

  return (
    <div className="app-shell">
      <div
        className="ambient-glow"
        style={{
          background: `radial-gradient(circle at 30% 30%, ${theme.color}, transparent 65%), radial-gradient(circle at 75% 20%, #6366f1, transparent 60%)`,
        }}
      />

      <audio ref={audioRef} onEnded={() => setPlayingTrackId(null)} />

      <div className="container">
        {/* Header */}
        <header className="top-bar">
          <div className="brand">
            <div className="brand-icon">
              <Music size={22} />
            </div>
            <div>
              <h1>MoodWave</h1>
              <p>Real-time facial emotion detection &amp; music recommendations</p>
            </div>
          </div>

          <div className="header-actions">
            <span className="status-pill">
              <span className={`status-dot ${health.model_ready ? "" : "warn"}`} />
              {health.status === "ok"
                ? health.model_ready
                  ? "FER+ Model Ready"
                  : "Model Missing"
                : "Backend Offline"}
            </span>

            {profile ? (
              <>
                <span className="status-pill">
                  <User size={14} />
                  {profile.username}
                </span>
                <button className="btn btn-ghost btn-sm" onClick={handleLogout}>
                  <LogOut size={15} />
                  Sign out
                </button>
              </>
            ) : (
              <button className="btn btn-secondary btn-sm" onClick={() => setAuthModalOpen(true)}>
                <LogIn size={15} />
                Sign in / Register
              </button>
            )}
          </div>
        </header>

        {/* Main Workspace */}
        <div className="main-grid">
          {/* Left Panel: Emotion Detection */}
          <section className="panel">
            <div className="panel-header">
              <h2 className="panel-title">
                <Sparkles size={18} style={{ color: "var(--accent)" }} />
                Emotion Detector
              </h2>
            </div>

            <div className="tabs">
              <button
                className={`tab-btn ${inputMode === "webcam" ? "active" : ""}`}
                onClick={() => setInputMode("webcam")}
              >
                <Camera size={15} />
                Live Webcam
              </button>
              <button
                className={`tab-btn ${inputMode === "upload" ? "active" : ""}`}
                onClick={() => setInputMode("upload")}
              >
                <Upload size={15} />
                Upload Photo
              </button>
            </div>

            <div className="media-stage">
              {inputMode === "webcam" ? (
                <>
                  <video
                    ref={videoRef}
                    muted
                    playsInline
                    className="mirrored"
                    style={{ display: cameraActive ? "block" : "none" }}
                  />
                  {!cameraActive && (
                    <div className="stage-placeholder">
                      <Camera size={38} style={{ color: "var(--text-muted)" }} />
                      <div>Start your webcam to detect facial expressions in real time</div>
                      <button className="btn btn-primary" onClick={startCamera}>
                        <Camera size={16} />
                        Enable Webcam
                      </button>
                    </div>
                  )}
                </>
              ) : (
                <div
                  className={`dropzone ${isDragging ? "dragging" : ""}`}
                  onClick={() => fileInputRef.current?.click()}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setIsDragging(true);
                  }}
                  onDragLeave={() => setIsDragging(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setIsDragging(false);
                    handleSelectFile(e.dataTransfer.files?.[0]);
                  }}
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    hidden
                    onChange={(e) => handleSelectFile(e.target.files?.[0])}
                  />
                  {uploadPreviewUrl ? (
                    <img ref={uploadImgRef} src={uploadPreviewUrl} alt="Selected face" />
                  ) : (
                    <div className="stage-placeholder">
                      <Upload size={36} style={{ color: "var(--text-muted)" }} />
                      <div>Drop a portrait photo here or click to browse</div>
                    </div>
                  )}
                </div>
              )}
              <canvas ref={overlayCanvasRef} className="overlay-canvas" />
            </div>

            <div className="controls-row">
              {inputMode === "webcam" ? (
                <>
                  {cameraActive ? (
                    <>
                      <button
                        className="btn btn-primary"
                        onClick={captureAndAnalyze}
                        disabled={isAnalyzing}
                      >
                        <Sparkles size={16} />
                        {isAnalyzing ? "Analyzing..." : "Capture & Analyze"}
                      </button>
                      <button className="btn btn-secondary" onClick={stopCamera}>
                        <CameraOff size={16} />
                        Stop
                      </button>
                      <label className="toggle-label">
                        <input
                          type="checkbox"
                          checked={autoScan}
                          onChange={(e) => setAutoScan(e.target.checked)}
                        />
                        Auto-scan (4s)
                      </label>
                    </>
                  ) : null}
                </>
              ) : (
                <>
                  <button
                    className="btn btn-primary"
                    onClick={handleAnalyzeUpload}
                    disabled={!uploadedFile || isAnalyzing}
                  >
                    <Sparkles size={16} />
                    {isAnalyzing ? "Analyzing..." : "Analyze Emotion"}
                  </button>
                  <button
                    className="btn btn-secondary"
                    onClick={() => fileInputRef.current?.click()}
                  >
                    Choose Image
                  </button>
                </>
              )}
            </div>

            {warningMsg && <div className="alert-banner">{warningMsg}</div>}
            {errorMsg && <div className="error-banner">{errorMsg}</div>}

            {/* Emotion Scores */}
            {analysis && (
              <div className="analysis-card">
                <div className="analysis-top">
                  <div className="emotion-headline">
                    <span className="emotion-badge">{analysis.emotion}</span>
                  </div>
                  <span className="confidence-chip">
                    {Math.round((analysis.confidence || 0) * 100)}% confidence
                  </span>
                </div>
                <div className="score-bars">
                  {sortedScores.map(([label, score]) => (
                    <div className="score-row" key={label}>
                      <span className="score-name">{label}</span>
                      <div className="bar-track">
                        <div
                          className="bar-fill"
                          style={{
                            width: `${Math.max(2, Math.round(score * 100))}%`,
                            background: (EMOTION_THEMES[label] || EMOTION_THEMES.neutral).color,
                          }}
                        />
                      </div>
                      <span className="score-pct">{Math.round(score * 100)}%</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Quick Mood Selector */}
            <div className="mood-section">
              <span className="section-label">Or explore recommendations by mood</span>
              <div className="mood-pills">
                {EMOTIONS.map((mood) => (
                  <button
                    key={mood}
                    className={`mood-pill ${activeEmotion === mood ? "active" : ""}`}
                    onClick={() => fetchMusic(mood)}
                  >
                    {mood}
                  </button>
                ))}
              </div>
            </div>
          </section>

          {/* Right Panel: Music Suggestions */}
          <section className="panel">
            <div className="panel-header">
              <h2 className="panel-title">
                <Music size={18} style={{ color: "var(--accent)" }} />
                Music Suggestions — <span style={{ textTransform: "capitalize" }}>{activeEmotion}</span>
              </h2>
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => fetchMusic(activeEmotion)}
                disabled={loadingMusic}
              >
                <RefreshCw size={14} />
                Refresh
              </button>
            </div>

            {recommendations ? (
              <>
                <div className="playlist-hero">
                  <div className="playlist-meta">
                    <span className="source-tag">
                      {recommendations.source === "spotify" ? "Spotify Web API" : "Curated Mix"}
                    </span>
                    <h3>{recommendations.playlist.name}</h3>
                    <p>{recommendations.mood_description}</p>
                  </div>

                  <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                    <button
                      className="btn btn-secondary btn-sm"
                      onClick={() => setShowEmbed((prev) => !prev)}
                    >
                      {showEmbed ? "Hide Player" : "Embed Player"}
                    </button>
                    <a
                      className="btn btn-primary btn-sm"
                      href={recommendations.playlist.url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Open Playlist
                      <ExternalLink size={14} />
                    </a>
                  </div>
                </div>

                {showEmbed && recommendations.playlist.embed_url && (
                  <div className="embed-wrapper">
                    <iframe
                      title={recommendations.playlist.name}
                      src={`${recommendations.playlist.embed_url}?theme=0`}
                      width="100%"
                      height="152"
                      frameBorder="0"
                      allow="autoplay; clipboard-write; encrypted-media; fullscreen; picture-in-picture"
                      loading="lazy"
                    />
                  </div>
                )}

                <div className="track-list">
                  {recommendations.tracks.map((track) => {
                    const isPlaying = playingTrackId === track.track_id;
                    const isSaved = Boolean(savedTrackIds[track.track_id]);
                    return (
                      <div className="track-card" key={track.track_id}>
                        <div className="track-left">
                          {track.album_art ? (
                            <img className="track-art" src={track.album_art} alt={track.track_name} />
                          ) : (
                            <div className="track-art">
                              <Music size={20} />
                            </div>
                          )}
                          <div className="track-info">
                            <div className="track-title">{track.track_name}</div>
                            <div className="track-sub">
                              {track.artist}
                              {track.genre ? ` • ${track.genre}` : ""}
                              {track.duration_ms ? ` • ${formatDuration(track.duration_ms)}` : ""}
                            </div>
                          </div>
                        </div>

                        <div className="track-actions">
                          {track.preview_url && (
                            <button
                              className="btn btn-secondary btn-sm"
                              onClick={() => handleTogglePreview(track)}
                              title="Play 30s preview"
                            >
                              {isPlaying ? <Pause size={14} /> : <Play size={14} />}
                            </button>
                          )}
                          <button
                            className="btn btn-ghost btn-sm"
                            onClick={() => handleSaveTrack(track)}
                            title={token ? "Save to mood history" : "Sign in to save history"}
                          >
                            {isSaved ? <Check size={14} /> : "Save"}
                          </button>
                          <a
                            className="btn btn-secondary btn-sm"
                            href={track.url}
                            target="_blank"
                            rel="noreferrer"
                          >
                            Listen
                            <ExternalLink size={13} />
                          </a>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </>
            ) : (
              <div style={{ color: "var(--text-secondary)", padding: "2rem 0", textAlign: "center" }}>
                Loading recommendations...
              </div>
            )}
          </section>
        </div>

        {/* User History */}
        {profile && (
          <section className="panel history-panel">
            <div className="panel-header">
              <h2 className="panel-title">
                <History size={18} style={{ color: "var(--accent)" }} />
                Your Mood &amp; Listening History
              </h2>
              {profile.history.length > 0 && (
                <button
                  className="btn btn-ghost btn-sm"
                  onClick={async () => {
                    await clearUserHistory();
                    refreshProfile();
                  }}
                >
                  <Trash2 size={14} />
                  Clear All
                </button>
              )}
            </div>

            {profile.history.length === 0 ? (
              <p style={{ color: "var(--text-secondary)", margin: 0, fontSize: "0.9rem" }}>
                No scans or saved tracks yet. Analyze your mood or save a track above!
              </p>
            ) : (
              <div className="history-list">
                {profile.history.map((item) => (
                  <div className="history-card" key={item.id}>
                    <div className="history-meta">
                      <div className="history-emotion">
                        {item.emotion}
                        {item.confidence ? ` • ${Math.round(item.confidence * 100)}%` : ""}
                      </div>
                      <div className="history-track">
                        {item.track_name || "Mood Scan"}
                      </div>
                      {item.artist && (
                        <div style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                          {item.artist}
                        </div>
                      )}
                      <div className="history-date">
                        {new Date(item.created_at).toLocaleString()}
                      </div>
                    </div>
                    <button
                      className="btn btn-ghost btn-sm"
                      aria-label="Delete history item"
                      onClick={async () => {
                        await deleteHistoryEntry(item.id);
                        refreshProfile();
                      }}
                    >
                      <X size={14} />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}
      </div>

      {/* Auth Modal */}
      {authModalOpen && (
        <div className="modal-backdrop" onClick={() => setAuthModalOpen(false)}>
          <div className="modal-card" onClick={(e) => e.stopPropagation()}>
            <div className="panel-header" style={{ marginBottom: "1rem" }}>
              <h3>{authMode === "login" ? "Sign in to MoodWave" : "Create Account"}</h3>
              <button className="btn btn-ghost btn-sm" onClick={() => setAuthModalOpen(false)}>
                <X size={16} />
              </button>
            </div>

            <form onSubmit={handleAuthSubmit}>
              <div className="form-group">
                <label htmlFor="auth-username">Username</label>
                <input
                  id="auth-username"
                  type="text"
                  required
                  minLength={3}
                  value={authForm.username}
                  onChange={(e) => setAuthForm({ ...authForm, username: e.target.value })}
                  placeholder="Enter username"
                />
              </div>

              {authMode === "register" && (
                <div className="form-group">
                  <label htmlFor="auth-email">Email (optional)</label>
                  <input
                    id="auth-email"
                    type="email"
                    value={authForm.email}
                    onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })}
                    placeholder="you@example.com"
                  />
                </div>
              )}

              <div className="form-group">
                <label htmlFor="auth-password">Password</label>
                <input
                  id="auth-password"
                  type="password"
                  required
                  minLength={6}
                  value={authForm.password}
                  onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })}
                  placeholder="Minimum 6 characters"
                />
              </div>

              {authError && <div className="error-banner" style={{ marginBottom: "0.9rem" }}>{authError}</div>}

              <button
                type="submit"
                className="btn btn-primary"
                style={{ width: "100%" }}
                disabled={authSubmitting}
              >
                {authSubmitting
                  ? "Please wait..."
                  : authMode === "login"
                  ? "Sign In"
                  : "Create Account"}
              </button>
            </form>

            <div style={{ marginTop: "1rem", textAlign: "center", fontSize: "0.85rem", color: "var(--text-secondary)" }}>
              {authMode === "login" ? (
                <>
                  New here?{" "}
                  <button
                    className="btn btn-ghost btn-sm"
                    onClick={() => {
                      setAuthMode("register");
                      setAuthError("");
                    }}
                  >
                    Create an account
                  </button>
                </>
              ) : (
                <>
                  Already have an account?{" "}
                  <button
                    className="btn btn-ghost btn-sm"
                    onClick={() => {
                      setAuthMode("login");
                      setAuthError("");
                    }}
                  >
                    Sign in
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

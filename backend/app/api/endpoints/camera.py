from fastapi import APIRouter

from app.services.camera_service import start_camera, stop_camera

router = APIRouter()


@router.get("/live")
def live_emotion_detection():
    """
    Start local webcam-based emotion detection in a background thread.
    Press 'q' in the OpenCV window or call POST /api/camera/stop to quit.
    """
    started = start_camera()
    if not started:
        return {"status": "Camera feed is already running."}
    return {"status": "Camera started. Press 'q' in the feed window to quit."}


@router.post("/stop")
def stop_live_camera():
    stopped = stop_camera()
    return {"status": "Camera stopped." if stopped else "Camera is not running."}

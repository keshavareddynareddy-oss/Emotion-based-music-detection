import threading
from typing import Optional

import cv2
import numpy as np

from app.services.emotion_service import analyze_frame
from app.utils.logger import logger

_camera_thread: Optional[threading.Thread] = None
_stop_event = threading.Event()


def detect_emotion_from_frame(frame: np.ndarray) -> dict:
    return analyze_frame(frame)


def _camera_loop() -> None:
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        logger.error("Could not open local camera device 0")
        return

    try:
        while not _stop_event.is_set():
            ret, frame = cap.read()
            if not ret:
                break

            result = detect_emotion_from_frame(frame)
            emotion = result["emotion"]
            confidence = result["confidence"]
            box = result.get("face_box")

            if box:
                x, y, w, h = box["x"], box["y"], box["w"], box["h"]
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 229, 160), 2)
                label = f"{emotion.upper()} ({int(confidence * 100)}%)"
            else:
                label = "No face detected"

            cv2.putText(
                frame,
                label,
                (15, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.9,
                (0, 229, 160),
                2,
            )
            cv2.imshow("Emotion Detection", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


def start_camera() -> bool:
    global _camera_thread
    if _camera_thread and _camera_thread.is_alive():
        return False

    _stop_event.clear()
    _camera_thread = threading.Thread(target=_camera_loop, daemon=True)
    _camera_thread.start()
    return True


def stop_camera() -> bool:
    if _camera_thread and _camera_thread.is_alive():
        _stop_event.set()
        return True
    return False

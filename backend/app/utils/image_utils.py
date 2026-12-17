from typing import Optional
import cv2
import numpy as np


def decode_image_bytes(image_bytes: bytes) -> Optional[np.ndarray]:
    if not image_bytes:
        return None
    np_arr = np.frombuffer(image_bytes, np.uint8)
    if np_arr.size == 0:
        return None
    return cv2.imdecode(np_arr, cv2.IMREAD_COLOR)


def preprocess_face(img: np.ndarray, size: tuple[int, int] = (64, 64)) -> np.ndarray:
    """Convert BGR or grayscale image crop to (1, 1, 64, 64) float32 tensor for FER+."""
    if img.ndim == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = img
    resized = cv2.resize(gray, size, interpolation=cv2.INTER_AREA)
    tensor = resized.astype(np.float32).reshape(1, 1, size[1], size[0])
    return tensor

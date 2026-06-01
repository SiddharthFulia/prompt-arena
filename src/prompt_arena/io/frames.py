from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def extract_frames(video_path: Path | str, n: int = 4) -> list[np.ndarray]:
    """Return `n` evenly-spaced BGR frames from a video, or [] on failure."""
    path = str(video_path)
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        return []
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total <= 0:
        cap.release()
        return []

    if total < n:
        indices = list(range(total))
    else:
        # skip frame 0 and total-1 — they're often black-bar splash frames
        step = total / (n + 1)
        indices = [int(step * (i + 1)) for i in range(n)]

    frames: list[np.ndarray] = []
    for idx in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if ok and frame is not None:
            frames.append(frame)
    cap.release()
    return frames


def video_meta(video_path: Path | str) -> dict[str, float | int]:
    """Return fps / frame_count / duration / width / height for a video."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return {}
    fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    return {
        "fps": fps,
        "frame_count": frame_count,
        "duration_seconds": (frame_count / fps) if fps else 0.0,
        "width": width,
        "height": height,
    }

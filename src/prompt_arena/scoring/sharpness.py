from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from prompt_arena.io.frames import extract_frames


def laplacian_variance(frame: np.ndarray) -> float:
    """Variance of the Laplacian for a single BGR frame."""
    if frame.ndim == 3:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    else:
        gray = frame
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    return float(lap.var())


def sharpness(video_path: Path | str, n: int = 4) -> float:
    """Average Laplacian-variance sharpness across `n` evenly spaced frames."""
    frames = extract_frames(video_path, n=n)
    if not frames:
        return 0.0
    return float(np.mean([laplacian_variance(f) for f in frames]))

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def motion_energy(video_path: Path | str, max_pairs: int = 20) -> float:
    """Mean magnitude of Farneback dense flow across the clip."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return 0.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total < 2:
        cap.release()
        return 0.0

    pairs = min(max_pairs, total - 1)
    if pairs <= 0:
        cap.release()
        return 0.0
    step = max(1, (total - 1) // pairs)
    starts = list(range(0, total - 1, step))[:pairs]

    magnitudes: list[float] = []
    for s in starts:
        cap.set(cv2.CAP_PROP_POS_FRAMES, s)
        ok1, f1 = cap.read()
        ok2, f2 = cap.read()
        if not (ok1 and ok2):
            continue
        g1 = cv2.cvtColor(f1, cv2.COLOR_BGR2GRAY)
        g2 = cv2.cvtColor(f2, cv2.COLOR_BGR2GRAY)
        # downsample for speed — flow magnitude scales linearly with size
        g1 = cv2.resize(g1, (160, 90))
        g2 = cv2.resize(g2, (160, 90))
        flow = cv2.calcOpticalFlowFarneback(
            g1, g2, None,
            pyr_scale=0.5, levels=3, winsize=15,
            iterations=2, poly_n=5, poly_sigma=1.2, flags=0,
        )
        mag = np.sqrt(flow[..., 0] ** 2 + flow[..., 1] ** 2)
        magnitudes.append(float(mag.mean()))

    cap.release()
    if not magnitudes:
        return 0.0
    return float(np.mean(magnitudes))

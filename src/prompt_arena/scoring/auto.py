from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import cv2
import numpy as np

from prompt_arena.io.frames import extract_frames
from prompt_arena.models import Variant

# TODO: swap HSV histogram for CLIP embeddings when a vision backend is wired up.


def hsv_embed(frame: np.ndarray, bins: tuple[int, int, int] = (8, 8, 8)) -> np.ndarray:
    """L2-normalised flat HSV histogram for a single BGR frame."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1, 2], None, list(bins), [0, 180, 0, 256, 0, 256])
    hist = hist.flatten().astype(np.float32)
    norm = float(np.linalg.norm(hist))
    if norm == 0.0:
        return hist
    return hist / norm


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity between two flat vectors."""
    if a.shape != b.shape:
        return 0.0
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


def mean_embed(frames: Iterable[np.ndarray]) -> np.ndarray | None:
    embs = [hsv_embed(f) for f in frames]
    if not embs:
        return None
    return np.mean(np.stack(embs, axis=0), axis=0)


class AutoScorer:
    """Score variants by cosine similarity vs a reference clip."""

    name = "auto"

    def __init__(self, reference: Path | str | None = None, n_frames: int = 4) -> None:
        self.reference = Path(reference) if reference else None
        self.n_frames = n_frames
        self._ref_embedding: np.ndarray | None = None
        if self.reference and self.reference.exists():
            ref_frames = extract_frames(self.reference, n=n_frames)
            self._ref_embedding = mean_embed(ref_frames)

    def score(self, variant: Variant) -> dict[str, float]:
        if variant.video_path is None or not Path(variant.video_path).exists():
            return {"similarity": 0.0}
        frames = extract_frames(variant.video_path, n=self.n_frames)
        emb = mean_embed(frames)
        if emb is None or self._ref_embedding is None:
            return {"similarity": 0.0}
        return {"similarity": cosine(emb, self._ref_embedding)}

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from prompt_arena.scoring.sharpness import laplacian_variance, sharpness


def _make_clip(path: Path, frames: list[np.ndarray], fps: int = 24) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    h, w = frames[0].shape[:2]
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, fps, (w, h))
    for f in frames:
        writer.write(f)
    writer.release()


def _sharp_frame(seed: int = 0) -> np.ndarray:
    h, w = 240, 320
    img = np.zeros((h, w, 3), dtype=np.uint8)
    cell = 20
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if ((x // cell) + (y // cell)) % 2 == 0:
                img[y : y + cell, x : x + cell] = 255
    return img


def _blurry_frame() -> np.ndarray:
    sharp = _sharp_frame()
    return cv2.GaussianBlur(sharp, (31, 31), 10)


class TestLaplacianVariance:
    def test_blurry_frame_has_low_variance(self) -> None:
        assert laplacian_variance(_blurry_frame()) < laplacian_variance(_sharp_frame())

    def test_uniform_frame_is_zero(self) -> None:
        uniform = np.full((100, 100, 3), 128, dtype=np.uint8)
        assert laplacian_variance(uniform) == 0.0

    def test_returns_float(self) -> None:
        assert isinstance(laplacian_variance(_sharp_frame()), float)


class TestSharpnessAcrossClip:
    def test_sharp_clip_scores_higher_than_blurry(self, tmp_path: Path) -> None:
        sharp_clip = tmp_path / "sharp.mp4"
        blurry_clip = tmp_path / "blurry.mp4"
        _make_clip(sharp_clip, [_sharp_frame() for _ in range(20)])
        _make_clip(blurry_clip, [_blurry_frame() for _ in range(20)])
        assert sharpness(sharp_clip) > sharpness(blurry_clip)

    def test_missing_file_returns_zero(self, tmp_path: Path) -> None:
        assert sharpness(tmp_path / "missing.mp4") == 0.0

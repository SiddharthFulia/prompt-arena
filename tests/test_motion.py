from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from prompt_arena.scoring.motion import motion_energy


def _make_translation_clip(
    path: Path,
    n_frames: int = 30,
    width: int = 320,
    height: int = 240,
    dx_per_frame: int = 4,
    fps: int = 24,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, fps, (width, height))
    sq_size = 60
    for i in range(n_frames):
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        x = (i * dx_per_frame) % (width - sq_size)
        y = (height - sq_size) // 2
        cv2.rectangle(frame, (x, y), (x + sq_size, y + sq_size), (255, 255, 255), -1)
        writer.write(frame)
    writer.release()


def _make_static_clip(path: Path, n_frames: int = 30) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(path), fourcc, 24.0, (160, 120))
    frame = np.full((120, 160, 3), 128, dtype=np.uint8)
    for _ in range(n_frames):
        writer.write(frame)
    writer.release()


class TestMotionEnergy:
    def test_static_clip_has_near_zero_motion(self, tmp_path: Path) -> None:
        clip = tmp_path / "static.mp4"
        _make_static_clip(clip)
        assert motion_energy(clip) < 0.5

    def test_moving_square_has_positive_motion(self, tmp_path: Path) -> None:
        clip = tmp_path / "moving.mp4"
        _make_translation_clip(clip, dx_per_frame=4)
        assert motion_energy(clip) > 0.0

    def test_higher_displacement_yields_higher_motion(self, tmp_path: Path) -> None:
        slow = tmp_path / "slow.mp4"
        fast = tmp_path / "fast.mp4"
        _make_translation_clip(slow, dx_per_frame=2)
        _make_translation_clip(fast, dx_per_frame=8)
        m_slow = motion_energy(slow)
        m_fast = motion_energy(fast)
        assert m_fast > m_slow

    def test_missing_file_returns_zero(self, tmp_path: Path) -> None:
        assert motion_energy(tmp_path / "does-not-exist.mp4") == 0.0

    @pytest.mark.parametrize("dx", [2, 4, 8])
    def test_analytical_lower_bound(self, tmp_path: Path, dx: int) -> None:
        clip = tmp_path / f"clip_{dx}.mp4"
        _make_translation_clip(clip, dx_per_frame=dx)
        m = motion_energy(clip)
        assert m > 0.0
        assert m < dx * 4  # sanity upper bound

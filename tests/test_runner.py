from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np

from prompt_arena.generators.registry import BaseGenerator
from prompt_arena.runner import Arena
from prompt_arena.scoring.composite import CompositeScorer


class MockGenerator(BaseGenerator):
    """Writes a tiny synthetic clip per prompt."""

    name = "mock"

    def __init__(self, frames: int = 5) -> None:
        self.frames = frames

    def generate(self, prompt: str, out_path: Path, **kwargs: Any) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(out_path), fourcc, 24.0, (160, 120))
        # hash of prompt → distinct colour so variants differ
        seed = abs(hash(prompt)) % 255
        for i in range(self.frames):
            frame = np.full((120, 160, 3), (seed + i) % 255, dtype=np.uint8)
            writer.write(frame)
        writer.release()
        return out_path


class TestArenaRunner:
    def test_run_creates_storage_layout(self, tmp_path: Path) -> None:
        arena = Arena(
            prompts=["a", "b"],
            generator=MockGenerator(),
            out_dir=tmp_path / "run",
            score_mode="none",
        )
        result = arena.run()
        run = result.run
        assert (run.out_dir / "videos" / "v00.mp4").exists()
        assert (run.out_dir / "videos" / "v01.mp4").exists()
        assert (run.out_dir / "run.json").exists()
        assert len(run.variants) == 2

    def test_auto_score_populates_scores(self, tmp_path: Path) -> None:
        arena = Arena(
            prompts=["aaa", "bbb", "ccc"],
            generator=MockGenerator(),
            out_dir=tmp_path / "run",
            score_mode="auto",
            scorer=CompositeScorer(reference=None),
        )
        result = arena.run()
        for v in result.run.variants:
            assert "composite" in v.scores
            assert "motion" in v.scores
            assert "sharpness" in v.scores

    def test_leaderboard_sorts_by_rating(self, tmp_path: Path) -> None:
        arena = Arena(
            prompts=["x", "y", "z"],
            generator=MockGenerator(),
            out_dir=tmp_path / "run",
            score_mode="none",
        )
        result = arena.run()
        result.run.variants[0].rating = 1700.0
        result.run.variants[1].rating = 1500.0
        result.run.variants[2].rating = 1800.0
        board = result.leaderboard()
        assert [v.id for v in board][:3] == ["v02", "v00", "v01"]

    def test_storage_round_trip(self, tmp_path: Path) -> None:
        from prompt_arena.io.storage import RunStorage

        arena = Arena(
            prompts=["x", "y"],
            generator=MockGenerator(),
            out_dir=tmp_path / "run",
            score_mode="none",
        )
        arena.run()
        loaded = RunStorage(tmp_path / "run").load_run()
        assert len(loaded.variants) == 2
        assert loaded.variants[0].id == "v00"

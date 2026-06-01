from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from prompt_arena.models import Variant
from prompt_arena.scoring.auto import AutoScorer
from prompt_arena.scoring.motion import motion_energy
from prompt_arena.scoring.sharpness import sharpness


def _normalise(values: list[float]) -> list[float]:
    if not values:
        return values
    lo, hi = min(values), max(values)
    # all-equal collapses to 1.0 — otherwise composite becomes degenerate
    if hi - lo < 1e-9:
        return [1.0 for _ in values]
    return [(v - lo) / (hi - lo) for v in values]


class CompositeScorer:
    """Weighted blend of similarity + motion + sharpness; min-max normalised per run."""

    name = "composite"

    def __init__(
        self,
        reference: Path | str | None = None,
        weights: dict[str, float] | None = None,
        n_frames: int = 4,
    ) -> None:
        self.auto = AutoScorer(reference=reference, n_frames=n_frames)
        self.n_frames = n_frames
        self.weights = weights or {"similarity": 0.5, "motion": 0.3, "sharpness": 0.2}

    def score_batch(self, variants: Sequence[Variant]) -> None:
        """Compute per-variant scores in-place on Variant.scores."""
        sims = [self.auto.score(v).get("similarity", 0.0) for v in variants]
        motions = [
            motion_energy(v.video_path) if v.video_path else 0.0 for v in variants
        ]
        sharps = [
            sharpness(v.video_path, n=self.n_frames) if v.video_path else 0.0
            for v in variants
        ]

        n_sim = _normalise(sims)
        n_mot = _normalise(motions)
        n_shp = _normalise(sharps)

        ws = self.weights
        for i, v in enumerate(variants):
            v.scores["similarity"] = float(sims[i])
            v.scores["motion"] = float(motions[i])
            v.scores["sharpness"] = float(sharps[i])
            v.scores["similarity_n"] = float(n_sim[i])
            v.scores["motion_n"] = float(n_mot[i])
            v.scores["sharpness_n"] = float(n_shp[i])
            v.scores["composite"] = float(
                ws["similarity"] * n_sim[i]
                + ws["motion"] * n_mot[i]
                + ws["sharpness"] * n_shp[i]
            )

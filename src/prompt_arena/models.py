from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Variant:
    """A single prompt variant that gets generated and scored."""

    id: str
    prompt: str
    generator: str = "unknown"
    metadata: dict[str, Any] = field(default_factory=dict)
    video_path: Path | None = None
    scores: dict[str, float] = field(default_factory=dict)
    rating: float = 1500.0  # ELO starting point
    votes_for: int = 0
    votes_against: int = 0

    @property
    def total_votes(self) -> int:
        return self.votes_for + self.votes_against

    @property
    def win_rate(self) -> float:
        if self.total_votes == 0:
            return 0.0
        return self.votes_for / self.total_votes


@dataclass
class Vote:
    """A single pairwise human vote."""

    winner_id: str
    loser_id: str
    voter: str = "human"
    timestamp: str = field(default_factory=_utcnow_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "winner_id": self.winner_id,
            "loser_id": self.loser_id,
            "voter": self.voter,
            "timestamp": self.timestamp,
        }


@dataclass
class Run:
    """A set of variants generated under one config."""

    run_id: str
    variants: list[Variant]
    out_dir: Path
    created_at: str = field(default_factory=_utcnow_iso)
    generator_name: str = "unknown"
    score_mode: str = "auto"
    reference: Path | None = None

    def variant_by_id(self, vid: str) -> Variant | None:
        for v in self.variants:
            if v.id == vid:
                return v
        return None


@dataclass
class Result:
    """Final outcome of a run, ready for report rendering."""

    run: Run
    votes: list[Vote] = field(default_factory=list)

    def leaderboard(self) -> list[Variant]:
        return sorted(
            self.run.variants,
            key=lambda v: (v.rating, v.scores.get("composite", 0.0)),
            reverse=True,
        )

    def winner(self) -> Variant | None:
        board = self.leaderboard()
        return board[0] if board else None

    def write_report(self, path: Path | str) -> Path:
        from prompt_arena.report.markdown import render_report

        out = Path(path)
        out.write_text(render_report(self), encoding="utf-8")
        return out

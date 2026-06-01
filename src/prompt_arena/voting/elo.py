from __future__ import annotations

from dataclasses import dataclass, field

K_DEFAULT = 32.0
RATING_START = 1500.0


def expected_score(rating_a: float, rating_b: float) -> float:
    """P(A beats B) given their ratings — canonical Elo formula."""
    return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0))


def update_pair(
    rating_a: float,
    rating_b: float,
    score_a: float,
    k: float = K_DEFAULT,
) -> tuple[float, float]:
    """Updated (a', b') after one bout. Constant-sum: a + b is preserved exactly."""
    if not 0.0 <= score_a <= 1.0:
        raise ValueError(f"score_a must be in [0, 1], got {score_a}")
    exp_a = expected_score(rating_a, rating_b)
    delta = k * (score_a - exp_a)
    return rating_a + delta, rating_b - delta


@dataclass
class EloPool:
    """Pool of competitors with their current ELO ratings."""

    k: float = K_DEFAULT
    ratings: dict[str, float] = field(default_factory=dict)

    def ensure(self, player_id: str) -> None:
        if player_id not in self.ratings:
            self.ratings[player_id] = RATING_START

    def record(self, winner_id: str, loser_id: str, draw: bool = False) -> tuple[float, float]:
        """Record a bout and return (winner_new, loser_new) ratings."""
        if winner_id == loser_id:
            raise ValueError("winner and loser cannot be the same player")
        self.ensure(winner_id)
        self.ensure(loser_id)
        score_winner = 0.5 if draw else 1.0
        new_w, new_l = update_pair(
            self.ratings[winner_id],
            self.ratings[loser_id],
            score_winner,
            k=self.k,
        )
        self.ratings[winner_id] = new_w
        self.ratings[loser_id] = new_l
        return new_w, new_l

    def leaderboard(self) -> list[tuple[str, float]]:
        return sorted(self.ratings.items(), key=lambda kv: kv[1], reverse=True)

    def total(self) -> float:
        """Invariant: sum of all ratings is preserved across record() calls."""
        return sum(self.ratings.values())

from __future__ import annotations

import itertools
import random
from collections.abc import Callable, Iterable
from pathlib import Path

from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from prompt_arena.models import Variant, Vote
from prompt_arena.voting.elo import EloPool
from prompt_arena.voting.log import VoteLog


class PairVoter:
    """Interactive pair-wise voter built with rich. Press 1/2/t/q."""

    def __init__(
        self,
        variants: list[Variant],
        log: VoteLog,
        pool: EloPool | None = None,
        max_pairs: int | None = None,
        seed: int | None = None,
        console: Console | None = None,
        # exposed so tests can drive the loop without a real TTY
        input_fn: Callable[[str, list[str]], str] | None = None,
    ) -> None:
        if len(variants) < 2:
            raise ValueError("need at least 2 variants to vote")
        self.variants = variants
        self.log = log
        self.pool = pool or EloPool()
        for v in variants:
            self.pool.ensure(v.id)
            self.pool.ratings[v.id] = v.rating
        self.max_pairs = max_pairs
        self.rng = random.Random(seed)
        self.console = console or Console()
        self.input_fn = input_fn or self._default_input

    @staticmethod
    def _default_input(prompt: str, choices: list[str]) -> str:
        return Prompt.ask(prompt, choices=choices, default=choices[0])

    def _all_pairs(self) -> list[tuple[Variant, Variant]]:
        pairs = list(itertools.combinations(self.variants, 2))
        self.rng.shuffle(pairs)
        if self.max_pairs is not None:
            pairs = pairs[: self.max_pairs]
        return pairs

    def _render_pair(self, a: Variant, b: Variant, idx: int, total: int) -> None:
        table = Table.grid(padding=1)
        table.add_column()
        table.add_column()

        left = Panel(
            f"[bold]Variant 1[/bold] — {a.id}\n\n[i]{a.prompt}[/i]\n\n"
            f"video: {a.video_path}\nrating: {self.pool.ratings.get(a.id, 1500):.1f}\n"
            f"composite: {a.scores.get('composite', 0.0):.3f}",
            border_style="cyan",
        )
        right = Panel(
            f"[bold]Variant 2[/bold] — {b.id}\n\n[i]{b.prompt}[/i]\n\n"
            f"video: {b.video_path}\nrating: {self.pool.ratings.get(b.id, 1500):.1f}\n"
            f"composite: {b.scores.get('composite', 0.0):.3f}",
            border_style="magenta",
        )
        self.console.rule(f"[yellow]vote {idx}/{total}[/yellow]")
        self.console.print(Columns([left, right]))

    def run(self) -> list[Vote]:
        pairs = self._all_pairs()
        votes: list[Vote] = []
        for i, (a, b) in enumerate(pairs, start=1):
            self._render_pair(a, b, i, len(pairs))
            choice = self.input_fn(
                "winner? 1=left, 2=right, t=tie, q=quit",
                ["1", "2", "t", "q"],
            )
            if choice == "q":
                break
            if choice == "t":
                self.pool.record(a.id, b.id, draw=True)
                vote = Vote(winner_id=a.id, loser_id=b.id, voter="human-tie")
            elif choice == "1":
                self.pool.record(a.id, b.id)
                a.votes_for += 1
                b.votes_against += 1
                vote = Vote(winner_id=a.id, loser_id=b.id)
            else:
                self.pool.record(b.id, a.id)
                b.votes_for += 1
                a.votes_against += 1
                vote = Vote(winner_id=b.id, loser_id=a.id)
            self.log.append(vote)
            votes.append(vote)

        for v in self.variants:
            v.rating = self.pool.ratings.get(v.id, v.rating)
        return votes


def replay_votes(pool: EloPool, votes: Iterable[Vote]) -> None:
    """Replay a sequence of votes through an ELO pool."""
    for v in votes:
        if v.voter == "human-tie":
            pool.record(v.winner_id, v.loser_id, draw=True)
        else:
            pool.record(v.winner_id, v.loser_id)


def votes_from_log(path: Path | str) -> list[Vote]:
    return VoteLog(path).read_all()

from __future__ import annotations

import uuid
from collections.abc import Sequence
from pathlib import Path

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from prompt_arena.generators.registry import BaseGenerator, GenerationError
from prompt_arena.io.storage import RunStorage
from prompt_arena.models import Result, Run, Variant
from prompt_arena.scoring.composite import CompositeScorer
from prompt_arena.voting.elo import EloPool
from prompt_arena.voting.log import VoteLog
from prompt_arena.voting.tui import PairVoter, replay_votes


class Arena:
    """Orchestrates generate -> score -> vote across N prompt variants."""

    def __init__(
        self,
        prompts: Sequence[str],
        generator: BaseGenerator,
        out_dir: Path | str,
        scorer: CompositeScorer | None = None,
        score_mode: str = "auto",
        reference: Path | str | None = None,
        run_id: str | None = None,
        console: Console | None = None,
    ) -> None:
        if not prompts:
            raise ValueError("Arena needs at least one prompt")
        self.prompts = list(prompts)
        self.generator = generator
        self.out_dir = Path(out_dir)
        self.score_mode = score_mode
        self.reference = Path(reference) if reference else None
        self.scorer = scorer or CompositeScorer(reference=self.reference)
        self.run_id = run_id or uuid.uuid4().hex[:8]
        self.console = console or Console()
        self.storage = RunStorage(self.out_dir)

    def _build_variants(self) -> list[Variant]:
        variants: list[Variant] = []
        for i, prompt in enumerate(self.prompts):
            vid = f"v{i:02d}"
            variants.append(
                Variant(
                    id=vid,
                    prompt=prompt,
                    generator=self.generator.name,
                    metadata=self.generator.metadata(),
                )
            )
        return variants

    def generate_all(self, variants: list[Variant]) -> None:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
            transient=True,
        ) as progress:
            task = progress.add_task("generating", total=len(variants))
            for v in variants:
                progress.update(task, description=f"generating {v.id}")
                out = self.storage.video_path(v.id)
                try:
                    path = self.generator.generate(v.prompt, out)
                    v.video_path = path
                except GenerationError as exc:
                    self.console.print(f"[red]variant {v.id} failed: {exc}[/red]")
                    v.metadata["error"] = str(exc)
                progress.advance(task)

    def score_all(self, variants: list[Variant]) -> None:
        live = [v for v in variants if v.video_path and Path(v.video_path).exists()]
        if not live:
            return
        self.scorer.score_batch(live)

    def vote(self, variants: list[Variant]) -> tuple[EloPool, list]:
        pool = EloPool()
        for v in variants:
            pool.ensure(v.id)
        log = VoteLog(self.storage.votes_jsonl)
        voter = PairVoter(variants=variants, log=log, pool=pool, console=self.console)
        votes = voter.run()
        return pool, votes

    def run(self) -> Result:
        self.storage.init()
        variants = self._build_variants()

        self.console.rule(f"[bold]prompt-arena run {self.run_id}[/bold]")
        self.console.print(
            f"generator: {self.generator.name}  |  prompts: {len(variants)}  |  "
            f"score-mode: {self.score_mode}"
        )

        self.generate_all(variants)

        if self.score_mode in {"auto", "both"}:
            self.score_all(variants)

        run = Run(
            run_id=self.run_id,
            variants=variants,
            out_dir=self.out_dir,
            generator_name=self.generator.name,
            score_mode=self.score_mode,
            reference=self.reference,
        )
        self.storage.save_run(run)

        votes_list: list = []
        if self.score_mode in {"human", "both"}:
            _, votes_list = self.vote(variants)
            self.storage.save_run(run)

        # fold in any previously-logged votes (resumed run)
        if self.storage.votes_jsonl.exists() and not votes_list:
            log_votes = VoteLog(self.storage.votes_jsonl).read_all()
            if log_votes:
                pool = EloPool()
                for v in variants:
                    pool.ensure(v.id)
                replay_votes(pool, log_votes)
                for v in variants:
                    v.rating = pool.ratings.get(v.id, v.rating)
                votes_list = log_votes
                self.storage.save_run(run)

        return Result(run=run, votes=votes_list)

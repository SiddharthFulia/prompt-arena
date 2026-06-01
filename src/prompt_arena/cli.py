from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from prompt_arena.generators.registry import get_generator, registered_names
from prompt_arena.io.storage import RunStorage
from prompt_arena.models import Result
from prompt_arena.report.markdown import render_report
from prompt_arena.runner import Arena
from prompt_arena.scoring.composite import CompositeScorer
from prompt_arena.version import __version__
from prompt_arena.voting.elo import EloPool
from prompt_arena.voting.log import VoteLog
from prompt_arena.voting.tui import PairVoter, replay_votes

app = typer.Typer(
    name="prompt-arena",
    help="A/B test video-generation prompts with auto scoring or human ELO voting.",
    no_args_is_help=True,
)
console = Console()


def _load_prompts(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [ln.strip() for ln in lines if ln.strip() and not ln.startswith("#")]


@app.command()
def run(
    prompts: Path = typer.Option(..., "--prompts", "-p", exists=True, help="Path to prompts file (one per line)."),
    generator: str = typer.Option("wan", "--generator", "-g", help=f"One of: {', '.join(registered_names())}."),
    out: Path = typer.Option(..., "--out", "-o", help="Output directory for this run."),
    score: str = typer.Option("auto", "--score", "-s", help="Scoring mode: auto | human | both | none."),
    reference: Optional[Path] = typer.Option(None, "--reference", "-r", help="Reference video for similarity."),
    endpoint: Optional[str] = typer.Option(None, "--endpoint", help="Override the generator endpoint URL."),
    api_key: Optional[str] = typer.Option(None, "--api-key", envvar="PROMPT_ARENA_API_KEY"),
    write_report_md: bool = typer.Option(True, "--report/--no-report", help="Write RUN_REPORT.md after run."),
) -> None:
    """Generate, score, and (optionally) vote on a set of prompt variants."""
    prompt_list = _load_prompts(prompts)
    if not prompt_list:
        typer.echo("no prompts found", err=True)
        raise typer.Exit(code=2)

    gen_kwargs: dict = {}
    if endpoint:
        gen_kwargs["endpoint"] = endpoint
    if api_key:
        gen_kwargs["api_key"] = api_key
    gen = get_generator(generator, **gen_kwargs)

    arena = Arena(
        prompts=prompt_list,
        generator=gen,
        out_dir=out,
        score_mode=score,
        reference=reference,
        console=console,
    )
    result = arena.run()

    if write_report_md:
        report_path = out / "RUN_REPORT.md"
        report_path.write_text(render_report(result), encoding="utf-8")
        console.print(f"[green]wrote[/green] {report_path}")

    board = result.leaderboard()
    if board:
        console.print(f"[bold]winner:[/bold] {board[0].id}  ELO={board[0].rating:.1f}")


@app.command()
def rescore(
    run_dir: Path = typer.Argument(..., exists=True),
    score: str = typer.Option("auto", "--score", "-s"),
    reference: Optional[Path] = typer.Option(None, "--reference", "-r"),
) -> None:
    """Re-score the videos in an existing run directory."""
    storage = RunStorage(run_dir)
    run_obj = storage.load_run()
    scorer = CompositeScorer(reference=reference or run_obj.reference)
    live = [v for v in run_obj.variants if v.video_path and Path(v.video_path).exists()]
    scorer.score_batch(live)
    run_obj.score_mode = score
    storage.save_run(run_obj)
    console.print(f"[green]rescored[/green] {len(live)} variants")


@app.command()
def vote(run_dir: Path = typer.Argument(..., exists=True)) -> None:
    """Launch the pair-voting TUI for an existing run directory."""
    storage = RunStorage(run_dir)
    run_obj = storage.load_run()
    pool = EloPool()
    for v in run_obj.variants:
        pool.ensure(v.id)
        pool.ratings[v.id] = v.rating
    log = VoteLog(storage.votes_jsonl)
    if log.path.exists():
        replay_votes(pool, log.read_all())
        for v in run_obj.variants:
            v.rating = pool.ratings.get(v.id, v.rating)
    voter = PairVoter(variants=run_obj.variants, log=log, pool=pool, console=console)
    voter.run()
    storage.save_run(run_obj)
    console.print(f"[green]votes saved[/green] -> {log.path}")


@app.command()
def report(run_dir: Path = typer.Argument(..., exists=True)) -> None:
    """Print a markdown report for an existing run directory to stdout."""
    storage = RunStorage(run_dir)
    run_obj = storage.load_run()
    votes = VoteLog(storage.votes_jsonl).read_all() if storage.votes_jsonl.exists() else []
    result = Result(run=run_obj, votes=votes)
    typer.echo(render_report(result))


@app.command()
def version() -> None:
    """Print the package version."""
    typer.echo(__version__)


@app.command()
def list_generators() -> None:
    """List registered generators."""
    for name in registered_names():
        typer.echo(name)


if __name__ == "__main__":
    app()

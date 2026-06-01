from __future__ import annotations

from pathlib import Path

from prompt_arena.models import Result, Run, Variant, Vote
from prompt_arena.report.chart import ascii_bar_chart
from prompt_arena.report.markdown import render_report


def _fixture_result(tmp_path: Path) -> Result:
    variants = [
        Variant(id="v00", prompt="prompt A", rating=1612.0, votes_for=4, votes_against=1,
                scores={"composite": 0.84, "similarity": 0.9, "motion": 1.2, "sharpness": 120.0}),
        Variant(id="v01", prompt="prompt B", rating=1500.0, votes_for=2, votes_against=2,
                scores={"composite": 0.5, "similarity": 0.5, "motion": 1.0, "sharpness": 100.0}),
        Variant(id="v02", prompt="prompt C", rating=1388.0, votes_for=0, votes_against=3,
                scores={"composite": 0.2, "similarity": 0.1, "motion": 0.4, "sharpness": 60.0}),
    ]
    run = Run(
        run_id="run-test",
        variants=variants,
        out_dir=tmp_path,
        generator_name="mock",
        score_mode="both",
    )
    votes = [
        Vote(winner_id="v00", loser_id="v01"),
        Vote(winner_id="v00", loser_id="v02"),
        Vote(winner_id="v01", loser_id="v02"),
    ]
    return Result(run=run, votes=votes)


class TestAsciiBarChart:
    def test_renders_one_line_per_item(self) -> None:
        chart = ascii_bar_chart([("a", 10.0), ("b", 5.0), ("c", 7.5)], width=10)
        assert len(chart.splitlines()) == 3

    def test_handles_empty(self) -> None:
        assert ascii_bar_chart([]) == "(no data)"

    def test_handles_all_equal(self) -> None:
        chart = ascii_bar_chart([("a", 1.0), ("b", 1.0)], width=5)
        assert "a" in chart
        assert "b" in chart


class TestMarkdownReport:
    def test_report_contains_winner_section(self, tmp_path: Path) -> None:
        result = _fixture_result(tmp_path)
        md = render_report(result)
        assert "## Winner" in md
        assert "v00" in md

    def test_report_contains_leaderboard_table(self, tmp_path: Path) -> None:
        result = _fixture_result(tmp_path)
        md = render_report(result)
        assert "## Leaderboard" in md
        assert "| Rank | ID | ELO |" in md
        assert "v00" in md and "v01" in md and "v02" in md

    def test_report_includes_rating_chart_block(self, tmp_path: Path) -> None:
        result = _fixture_result(tmp_path)
        md = render_report(result)
        assert "## Rating chart" in md
        assert "```" in md

    def test_report_writes_to_disk(self, tmp_path: Path) -> None:
        result = _fixture_result(tmp_path)
        out = tmp_path / "RUN_REPORT.md"
        result.write_report(out)
        assert out.exists()
        text = out.read_text(encoding="utf-8")
        assert text.startswith("# prompt-arena run")

    def test_report_handles_no_votes(self, tmp_path: Path) -> None:
        result = _fixture_result(tmp_path)
        result.votes = []
        md = render_report(result)
        assert "Votes cast:** 0" in md

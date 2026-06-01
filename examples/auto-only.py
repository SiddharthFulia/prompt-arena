from __future__ import annotations

from pathlib import Path

from prompt_arena import Arena, LTXGenerator
from prompt_arena.scoring.composite import CompositeScorer

REFERENCE = Path("ref.mp4")


def main() -> None:
    arena = Arena(
        prompts=[
            "city street at night, slow pan, cinematic colour grading",
            "night city street, gentle camera pan, filmic look",
            "urban night scene, panning shot, moody, cinematic",
        ],
        generator=LTXGenerator(endpoint="http://localhost:8002"),
        out_dir=Path("runs/auto-only"),
        score_mode="auto",
        reference=REFERENCE,
        scorer=CompositeScorer(
            reference=REFERENCE,
            weights={"similarity": 0.7, "motion": 0.15, "sharpness": 0.15},
        ),
    )
    result = arena.run()
    result.write_report("runs/auto-only/RUN_REPORT.md")
    for v in result.leaderboard():
        print(f"{v.id}: composite={v.scores.get('composite', 0):.3f}")


if __name__ == "__main__":
    main()

from __future__ import annotations

from pathlib import Path

from prompt_arena import Arena, WanGenerator
from prompt_arena.scoring.composite import CompositeScorer

PROMPTS = [
    "a slow dolly-in on a koi pond at golden hour, soft caustics, 24fps cinematic",
    "golden-hour koi pond, dolly-in 24fps, anamorphic lens, caustic light bouncing on the water",
    "koi pond at sunset, slow camera push-in, 24fps, soft golden caustics, cinematic look",
]


def main() -> None:
    arena = Arena(
        prompts=PROMPTS,
        generator=WanGenerator(endpoint="http://localhost:8000"),
        out_dir=Path("runs/three-prompts"),
        score_mode="auto",
        reference=Path("ref.mp4") if Path("ref.mp4").exists() else None,
        scorer=CompositeScorer(reference=Path("ref.mp4") if Path("ref.mp4").exists() else None),
    )
    result = arena.run()
    result.write_report("runs/three-prompts/RUN_REPORT.md")
    winner = result.winner()
    if winner:
        print(f"winner: {winner.id} — {winner.prompt!r}")


if __name__ == "__main__":
    main()

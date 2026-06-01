from __future__ import annotations

from pathlib import Path

from prompt_arena import Arena, WanGenerator

PROMPTS = [
    "a quiet alleyway in tokyo at night, rain, neon signs",
    "tokyo alleyway, rain-slick pavement, neon reflections, cinematic",
    "narrow neon-lit alley in tokyo, drizzling, anamorphic flares",
]


def main() -> None:
    arena = Arena(
        prompts=PROMPTS,
        generator=WanGenerator(endpoint="http://localhost:8000"),
        out_dir=Path("runs/human-vote"),
        score_mode="human",
    )
    result = arena.run()
    result.write_report("runs/human-vote/RUN_REPORT.md")


if __name__ == "__main__":
    main()

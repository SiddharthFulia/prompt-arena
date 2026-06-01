from __future__ import annotations

from pathlib import Path

from prompt_arena import Arena, HunyuanGenerator, WanGenerator
from prompt_arena.scoring.composite import CompositeScorer

PROMPT = "a slow dolly-in on a koi pond at golden hour, soft caustics, 24fps"


def main() -> None:
    out = Path("runs/wan-vs-hunyuan")

    wan_arena = Arena(
        prompts=[PROMPT],
        generator=WanGenerator(endpoint="http://localhost:8000", seconds=4),
        out_dir=out / "wan",
        score_mode="auto",
        scorer=CompositeScorer(),
    )
    wan_result = wan_arena.run()
    wan_result.write_report(out / "wan" / "RUN_REPORT.md")

    hy_arena = Arena(
        prompts=[PROMPT],
        generator=HunyuanGenerator(endpoint="http://localhost:8001", steps=50),
        out_dir=out / "hunyuan",
        score_mode="auto",
        scorer=CompositeScorer(),
    )
    hy_result = hy_arena.run()
    hy_result.write_report(out / "hunyuan" / "RUN_REPORT.md")

    print(f"wan composite:    {wan_result.run.variants[0].scores.get('composite', 0):.3f}")
    print(f"hunyuan composite:{hy_result.run.variants[0].scores.get('composite', 0):.3f}")


if __name__ == "__main__":
    main()

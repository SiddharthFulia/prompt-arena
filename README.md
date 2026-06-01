# prompt-arena

> A/B testing framework for video-generation prompts. Pit N prompt variants against each other across Wan / Hunyuan / LTX (or any callable), score the outputs with automated frame-pair embedding similarity and motion / sharpness measures, or open a tiny local TUI to vote pairwise and let ELO sort out the leaderboard.

[![CI](https://github.com/SiddharthFulia/prompt-arena/actions/workflows/ci.yml/badge.svg)](https://github.com/SiddharthFulia/prompt-arena/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

---

## Why

You wrote five variants of the same prompt:

> "a slow dolly-in on a koi pond at golden hour, soft caustics, 24fps cinematic"
>
> vs
>
> "golden-hour koi pond, dolly-in 24fps, anamorphic lens, caustic light bouncing on the water"
>
> vs three more.

You want to know which one your video model (Wan, Hunyuan, LTX, or your own pipeline) actually likes best. Eyeballing five generations side-by-side is fine for two prompts. It collapses at five, and is useless at twenty. `prompt-arena` runs the matrix, scores it, and tells you the winner.

## Two scoring modes

**Automated** — for when you have a reference clip or just want objective frame stats.
- Frame embedding cosine similarity vs a reference (HSV histogram, no model download)
- Mean optical-flow magnitude (motion energy)
- Laplacian variance (sharpness)
- Weighted composite score

**Human** — the only ground-truth that matters when there is no reference.
- Pair-wise voter built in `rich` TUI — shows two videos side by side, you press `1` or `2`
- ELO rating updates (K=32) after every vote
- Vote log written to `votes.jsonl` so you can replay or audit

## Install

```bash
pip install prompt-arena
# or, editable
git clone https://github.com/SiddharthFulia/prompt-arena
cd prompt-arena
pip install -e ".[dev]"
```

## CLI

```bash
# Run 5 prompt variants through Wan, score automatically
prompt-arena run \
  --prompts prompts.txt \
  --generator wan \
  --score auto \
  --reference ref.mp4 \
  --out runs/golden-hour-koi

# Same, but vote interactively
prompt-arena run \
  --prompts prompts.txt \
  --generator hunyuan \
  --score human \
  --out runs/golden-hour-koi

# Re-score an existing run dir
prompt-arena rescore runs/golden-hour-koi --score auto

# Vote on an existing run dir
prompt-arena vote runs/golden-hour-koi

# Render a markdown report
prompt-arena report runs/golden-hour-koi > RUN_REPORT.md
```

## Programmatic

```python
from prompt_arena import Arena, WanGenerator, AutoScorer

arena = Arena(
    prompts=[
        "golden-hour koi pond, slow dolly-in, 24fps cinematic",
        "koi pond at sunset, dolly-in, anamorphic lens",
        "koi pond, soft caustics, 24fps",
    ],
    generator=WanGenerator(endpoint="http://localhost:8000"),
    scorer=AutoScorer(reference="ref.mp4"),
    out_dir="runs/koi",
)

result = arena.run()
print(result.leaderboard())
result.write_report("RUN_REPORT.md")
```

## How ELO works here

After every pairwise vote, both variants' ratings move toward the expected outcome:

```
expected_A = 1 / (1 + 10 ** ((rating_B - rating_A) / 400))
rating_A += K * (score_A - expected_A)
rating_B += K * (score_B - expected_B)
```

with `K=32`. The update is a constant-sum game — `rating_A + rating_B` is preserved across the update, so the pool average stays at 1500. See [`docs/ELO.md`](./docs/ELO.md) for the full derivation and tests.

## Report

`prompt-arena report` walks the run directory and emits a markdown file:

- Leaderboard (sorted by ELO or composite)
- Winning prompt + thumbnail of best frame
- Per-variant: prompt text, generator metadata, scores, vote count, win rate
- ASCII bar chart of ratings

See [`docs/REPORT.md`](./docs/REPORT.md) for an example.

## Status

- [x] CLI
- [x] Wan / Hunyuan / LTX generator adapters
- [x] Local callable generator
- [x] Auto scoring (embedding + motion + sharpness)
- [x] Human voting TUI
- [x] ELO with symmetry property test
- [x] Markdown reports
- [ ] CLIP-based embedding (currently HSV histogram for zero-dep)
- [ ] Multi-judge ELO (one rating per judge)

## License

MIT &copy; 2026 Siddharth Fulia

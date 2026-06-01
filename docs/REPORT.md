# Report — how to read RUN_REPORT.md

Every run writes a `RUN_REPORT.md` into its output directory. Here's what each section means and how to use it.

## Header

```
- Generator: `wan`
- Score mode: `both`
- Reference: `ref.mp4`
- Variants: 5
- Votes cast: 23
- Created: `2026-06-01T14:23:11`
```

- **Generator** — which adapter ran (`wan` / `hunyuan` / `ltx` / `local`)
- **Score mode** — `auto` (no humans), `human` (only TUI votes), `both`, `none` (just generate)
- **Reference** — present only if you passed `--reference`; drives `similarity`
- **Votes cast** — total pairwise human votes across the whole run

## Winner

```
**`v02`** — ELO `1612.4`, composite `0.84`
```

The top of the leaderboard. The full prompt text follows, blockquoted.

Tie-break order is **ELO -> composite**. So if humans voted, ELO wins; if not, composite is the only ranker (because everyone stays at 1500).

## Leaderboard

A markdown table:

| Column | Meaning |
|---|---|
| Rank | 1 = best |
| ID | `v00`, `v01`, ... in submission order |
| ELO | Current rating (1500 = starting) |
| Composite | Weighted blend of similarity + motion + sharpness (0..1, normalised within run) |
| Similarity | Cosine similarity vs reference (0..1) — 0 if no reference |
| Motion | Mean optical-flow magnitude (pixels/frame) |
| Sharpness | Mean Laplacian variance (higher = sharper) |
| Votes (W/L) | Pair-wise wins / losses from the TUI |
| Win-rate | `W / (W + L)`, 0% if no votes |

### Reading it

- **ELO drift from 1500** tells you how confident the voters were. A spread of 1450..1550 across 30 votes means "voters disagree" or "the variants are genuinely close". A spread of 1300..1700 means voters strongly preferred the winner.
- **Composite without votes** still tells you something useful: shapes the prior, points the next iteration in a direction.

## Rating chart

```
v02 |##############################| 1612.40
v00 |####################          | 1543.10
v04 |##############                | 1502.20
v01 |#######                       | 1471.90
v03 |#                             | 1370.40
```

A plain-ASCII bar chart of the ratings. Min-max normalised to fit the terminal — the leftmost bar is always full-width, the rightmost is at minimum.

## Variants

One subsection per variant in leaderboard order. Each has:

- The full prompt text in a code block
- Path to the generated video
- Generator metadata (endpoint, model, seed, etc.)
- All scores including the per-metric normalised versions (`similarity_n`, `motion_n`, `sharpness_n`)
- Vote counts

Use this when you want to ask "*why* did this variant lose" — look at the per-metric breakdown.

## Hidden goodies

The report is plain markdown. Pipe it through `pandoc` for PDF, paste it into GitHub issues, or just open it with a markdown viewer.

The `run.json` and `votes.jsonl` files in the same directory contain the raw, machine-readable data for everything in the report — useful for piping into your own analysis.

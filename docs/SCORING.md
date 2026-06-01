# Scoring — auto vs human

`prompt-arena` ships two scoring modes. They answer different questions, and you should pick based on which question is yours.

## Auto

Reference-driven. You have a "this is the look I want" video, and you want to know which of N prompt variants gets closest to it.

Pipeline:

1. Pull N evenly-spaced frames from each generated clip and from the reference.
2. Compute an HSV-histogram embedding per frame, average across frames.
3. Cosine similarity of variant-mean vs reference-mean — `similarity`.
4. Mean magnitude of dense optical flow (Farneback) across the clip — `motion`.
5. Mean Laplacian variance across extracted frames — `sharpness`.
6. Min-max normalise each metric across the run, blend with weights `{similarity: 0.5, motion: 0.3, sharpness: 0.2}` — `composite`.

### When to use it

- Look-matching: "make it look like my reference"
- A/B-ing two models on the same prompt (no humans needed)
- Continuous integration — you can run it in headless CI on every prompt-template change

### Where it fails

- **Semantic mismatch.** An HSV histogram doesn't know what a "koi" is. Two videos with similar colour distribution but radically different content will score similarly.
- **No reference, no signal.** Without a reference clip, the `similarity` term is zero — composite falls back to motion + sharpness, which are blunt proxies.
- **Generators trained on different colour spaces** can score consistently lower without being worse.

If semantic matching matters, swap the HSV embed for CLIP (one-line change in `scoring/auto.py`) and accept the extra dependency.

## Human

Pair-wise voting. The user sees two variants side-by-side, picks a winner, and the system updates ELO ratings (K=32) after every vote. See [`ELO.md`](./ELO.md) for the math.

### When to use it

- No reference exists
- Aesthetic judgement matters more than measurable similarity
- You only need a partial ordering (the leaderboard) rather than absolute scores
- You want to capture preferences from multiple judges (write votes to one log, replay them through one pool)

### Where it fails

- **Cognitively expensive.** Voting on 10 variants = C(10, 2) = 45 pairs, minimum. Practically you'd cap at maybe 20-30 votes per session.
- **Vote bias.** Order effects, fatigue, voter-specific preferences — all real. The `voter` field in `Vote` is intentional so you can stratify later.
- **Cold start.** With few votes, ratings move violently. Don't over-interpret a leaderboard after 3 votes.

## Both

`--score both` runs auto first (cheap signal as a starting prior), then launches the TUI. The leaderboard at report time blends ELO (primary key) with composite (tiebreaker).

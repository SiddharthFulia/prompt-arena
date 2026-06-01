# ELO — the math and the K-factor choice

## The formula

For each pairwise match between players A and B with ratings `r_A` and `r_B`:

1. **Expected score** for A:

   ```
   E_A = 1 / (1 + 10 ** ((r_B - r_A) / 400))
   ```

   This is the probability A wins, derived from the assumption that player skill is normally distributed and the difference in skills determines the win probability.

2. **Actual score**:
   - 1.0 if A won
   - 0.5 for a draw
   - 0.0 if A lost

3. **Update**:

   ```
   r_A' = r_A + K * (S_A - E_A)
   r_B' = r_B + K * (S_B - E_B)
   ```

   where `S_A + S_B = 1` and (by construction) `E_A + E_B = 1`, so:

   ```
   r_A' + r_B' = r_A + r_B + K * ((S_A + S_B) - (E_A + E_B))
              = r_A + r_B + K * (1 - 1)
              = r_A + r_B
   ```

   **The sum is invariant.** This is the constant-sum property — every gain by one player is exactly matched by the other's loss. `prompt-arena`'s `EloPool.total()` returns this invariant; `tests/test_elo.py::test_pool_total_is_invariant` asserts it numerically across a sequence of matches.

## Why K=32?

FIDE (the chess governing body) uses three K-factors:

- **K=40** — new players (fewer than 30 rated games), under-18s. Big swings, fast convergence.
- **K=20** — established players. Slow, stable.
- **K=10** — top players (rating ≥ 2400). Tiny adjustments, dampens noise at the top.

For `prompt-arena` we use **K=32** by default — between "new player" and "established", because:

- Prompt variants are *always* new — every run starts from scratch
- Vote counts are small (10-50 per run, not 1000s like a real chess ladder)
- We want the leaderboard to settle within ~20 votes, not 200

You can override it: `EloPool(k=20)` for slower convergence (good when you have many judges and want stability), or `EloPool(k=64)` if you only have 5-10 votes and need fast separation.

## The 400-point gap

If `r_A - r_B = 400`, then `E_A = 10 / 11 ≈ 0.909`. So a 400-rating gap means the higher-rated player is expected to win roughly 91% of the time (10:1 odds).

This is the conventional anchoring of the ELO scale and is verified in `tests/test_elo.py::test_400_point_gap_gives_about_91pct`.

## Starting rating

All players start at **1500**, the chess convention. With K=32 and N variants, expected pool total stays at `1500 * N` regardless of how many votes are cast — useful for spot-checking the implementation.

## Replay

The `votes.jsonl` log is the canonical record. Given the same starting ratings (1500 across the board) and the same vote sequence, ELO is deterministic — so `replay_votes(pool, log.read_all())` is guaranteed to reproduce the final ratings of any historical run.

## References

- Elo, A. (1978). *The Rating of Chessplayers, Past and Present.*
- [FIDE Handbook §B.02](https://handbook.fide.com/) — K-factor rules
- Glickman, M. (1995). *The Glicko system.* — a refinement that tracks rating uncertainty; out of scope for this project but worth knowing about

# Contributing to prompt-arena

Thanks for considering a contribution. Issues, PRs, and adapters for new video models are all welcome.

## Development setup

```bash
git clone https://github.com/SiddharthFulia/prompt-arena
cd prompt-arena
python -m venv .venv
source .venv/bin/activate            # or .venv\Scripts\activate on Windows
pip install -e ".[dev]"
pytest
```

## What we accept

- **New generator adapters.** Drop a file into `src/prompt_arena/generators/`, subclass `BaseGenerator`, and call `register_generator("yourname", YourGenerator)` at module load.
- **Better embeddings.** The default HSV histogram is a placeholder — a CLIP-based embedding would be a strict upgrade for semantic matching. Keep it optional (no required GPU).
- **Multi-judge voting.** Aggregating ELO across N voters with weighting is a real feature gap.
- **Better tests.** Especially synthetic-clip fixtures with analytical ground truth.

## What we don't accept

- Adapters that hard-require commercial API keys without an open alternative.
- Embeddings that download multi-GB models by default. Make heavy dependencies opt-in.
- Anything that violates the constant-sum ELO property (`tests/test_elo.py` will fail).

## Code style

- Python 3.11+.
- `ruff` for linting, `mypy` (lenient) for type checks. Both run in CI.
- Type-hint public APIs; internal helpers can be loose.
- Keep modules small and grep-friendly — one concept per file.

## Tests

Every change touching scoring or voting needs a test. The bar for the ELO module is especially high:

- `update_pair` must preserve `r_A + r_B` exactly.
- `EloPool.total()` must be invariant across `record` calls.

If your PR breaks either, the CI matrix will catch it.

## License

By submitting a PR you agree your contribution is licensed under the MIT license of this repository.

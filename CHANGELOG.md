# Changelog

All notable changes to `prompt-arena` are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] — 2026-06-01

### Added

- Initial public release.
- Generators: Wan, Hunyuan, LTX, Local (callable).
- Generator registry for plugin-style additions.
- Auto scoring: HSV-histogram embedding similarity vs reference.
- Motion-energy scoring via Farneback dense optical flow.
- Sharpness scoring via Laplacian variance.
- Composite scorer with min-max normalisation and configurable weights.
- ELO rating pool with K=32 default, constant-sum updates.
- Pair-wise voting TUI built on `rich`.
- Append-only `votes.jsonl` log with replay support.
- Markdown report renderer with leaderboard, winner section, and ASCII chart.
- CLI: `run`, `rescore`, `vote`, `report`, `list-generators`, `version`.
- Test suite covering ELO symmetry, motion lower bounds, sharpness ordering, runner orchestration, and report rendering.
- Documentation: `SCORING.md`, `ELO.md`, `REPORT.md`.
- Four runnable examples: `wan-vs-hunyuan.py`, `three-prompts.py`, `human-vote.py`, `auto-only.py`.

[Unreleased]: https://github.com/SiddharthFulia/prompt-arena/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/SiddharthFulia/prompt-arena/releases/tag/v0.1.0

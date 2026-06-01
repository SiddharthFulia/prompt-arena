from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from prompt_arena.models import Run, Variant


class RunStorage:
    """On-disk layout for a single arena run."""

    def __init__(self, out_dir: Path | str) -> None:
        self.out_dir = Path(out_dir)
        self.videos_dir = self.out_dir / "videos"
        self.frames_dir = self.out_dir / "frames"
        self.run_json = self.out_dir / "run.json"
        self.votes_jsonl = self.out_dir / "votes.jsonl"
        self.report_md = self.out_dir / "RUN_REPORT.md"

    def init(self) -> None:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        self.frames_dir.mkdir(parents=True, exist_ok=True)

    def video_path(self, variant_id: str) -> Path:
        return self.videos_dir / f"{variant_id}.mp4"

    def frames_path(self, variant_id: str) -> Path:
        path = self.frames_dir / variant_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_run(self, run: Run) -> None:
        data = {
            "run_id": run.run_id,
            "created_at": run.created_at,
            "generator_name": run.generator_name,
            "score_mode": run.score_mode,
            "reference": str(run.reference) if run.reference else None,
            "out_dir": str(run.out_dir),
            "variants": [self._serialize_variant(v) for v in run.variants],
        }
        self.run_json.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def load_run(self) -> Run:
        data = json.loads(self.run_json.read_text(encoding="utf-8"))
        variants = [self._deserialize_variant(v) for v in data["variants"]]
        return Run(
            run_id=data["run_id"],
            variants=variants,
            out_dir=Path(data["out_dir"]),
            created_at=data["created_at"],
            generator_name=data["generator_name"],
            score_mode=data["score_mode"],
            reference=Path(data["reference"]) if data.get("reference") else None,
        )

    @staticmethod
    def _serialize_variant(v: Variant) -> dict[str, Any]:
        d = asdict(v)
        d["video_path"] = str(v.video_path) if v.video_path else None
        return d

    @staticmethod
    def _deserialize_variant(d: dict[str, Any]) -> Variant:
        return Variant(
            id=d["id"],
            prompt=d["prompt"],
            generator=d.get("generator", "unknown"),
            metadata=d.get("metadata", {}),
            video_path=Path(d["video_path"]) if d.get("video_path") else None,
            scores=d.get("scores", {}),
            rating=float(d.get("rating", 1500.0)),
            votes_for=int(d.get("votes_for", 0)),
            votes_against=int(d.get("votes_against", 0)),
        )

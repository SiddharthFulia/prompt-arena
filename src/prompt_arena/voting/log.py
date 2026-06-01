from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

from prompt_arena.models import Vote


class VoteLog:
    """Append-only JSONL of pairwise votes — replay-safe."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, vote: Vote) -> None:
        line = json.dumps(vote.to_dict(), ensure_ascii=False)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    def read_all(self) -> list[Vote]:
        if not self.path.exists():
            return []
        out: list[Vote] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            data = json.loads(line)
            out.append(
                Vote(
                    winner_id=data["winner_id"],
                    loser_id=data["loser_id"],
                    voter=data.get("voter", "human"),
                    timestamp=data.get("timestamp", ""),
                )
            )
        return out

    def __iter__(self) -> Iterator[Vote]:
        yield from self.read_all()

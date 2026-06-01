from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from prompt_arena.generators.registry import (
    BaseGenerator,
    GenerationError,
    register_generator,
)


class LocalGenerator(BaseGenerator):
    """Wrap any user-supplied callable that returns a path to a generated mp4."""

    name = "local"

    def __init__(
        self,
        fn: Callable[..., Path | str] | None = None,
        label: str = "local",
        **defaults: Any,
    ) -> None:
        if fn is None:
            raise ValueError("LocalGenerator requires `fn`")
        self.fn = fn
        self.label = label
        self.defaults = defaults

    def generate(self, prompt: str, out_path: Path, **kwargs: Any) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        merged = {**self.defaults, **kwargs}
        try:
            result = self.fn(prompt=prompt, out_path=out_path, **merged)
        except Exception as exc:
            raise GenerationError(f"local fn '{self.label}' raised: {exc}") from exc
        resolved = Path(result)
        if not resolved.exists():
            raise GenerationError(f"local fn returned non-existent path: {resolved}")
        return resolved

    def metadata(self) -> dict[str, Any]:
        return {"name": self.name, "label": self.label, "defaults": self.defaults}


register_generator("local", LocalGenerator)

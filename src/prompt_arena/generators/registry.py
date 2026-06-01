from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class GenerationError(RuntimeError):
    """Raised when a generator fails to produce a video."""


class BaseGenerator(ABC):
    """Interface every video generator must implement."""

    name: str = "base"

    @abstractmethod
    def generate(self, prompt: str, out_path: Path, **kwargs: Any) -> Path:
        """Generate a video for `prompt` and write it to `out_path`."""

    def metadata(self) -> dict[str, Any]:
        return {"name": self.name}


_REGISTRY: dict[str, type[BaseGenerator]] = {}


def register_generator(name: str, cls: type[BaseGenerator]) -> None:
    _REGISTRY[name] = cls


def get_generator(name: str, **kwargs: Any) -> BaseGenerator:
    if name not in _REGISTRY:
        raise KeyError(f"unknown generator '{name}'. registered: {sorted(_REGISTRY)}")
    return _REGISTRY[name](**kwargs)


def registered_names() -> list[str]:
    return sorted(_REGISTRY)

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import httpx

from prompt_arena.generators.registry import (
    BaseGenerator,
    GenerationError,
    register_generator,
)


class WanGenerator(BaseGenerator):
    """Wan text-to-video over HTTP submit/poll/fetch."""

    name = "wan"

    def __init__(
        self,
        endpoint: str = "http://localhost:8000",
        model: str = "wan-2.1-t2v",
        timeout: float = 600.0,
        poll_interval: float = 5.0,
        api_key: str | None = None,
        fps: int = 24,
        seconds: int = 4,
    ) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.poll_interval = poll_interval
        self.api_key = api_key
        self.fps = fps
        self.seconds = seconds

    def payload(self, prompt: str, **kwargs: Any) -> dict[str, Any]:
        return {
            "model": self.model,
            "prompt": prompt,
            "fps": kwargs.get("fps", self.fps),
            "seconds": kwargs.get("seconds", self.seconds),
            "seed": kwargs.get("seed", -1),
        }

    def _headers(self) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def generate(self, prompt: str, out_path: Path, **kwargs: Any) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with httpx.Client(timeout=self.timeout) as client:
            try:
                submit = client.post(
                    f"{self.endpoint}/generate",
                    json=self.payload(prompt, **kwargs),
                    headers=self._headers(),
                )
                submit.raise_for_status()
            except httpx.HTTPError as exc:
                raise GenerationError(f"wan submit failed: {exc}") from exc

            job = submit.json()
            job_id = job.get("id") or job.get("job_id")
            if not job_id:
                raise GenerationError(f"wan submit returned no id: {job}")

            deadline = time.monotonic() + self.timeout
            while time.monotonic() < deadline:
                status = client.get(
                    f"{self.endpoint}/jobs/{job_id}", headers=self._headers()
                )
                status.raise_for_status()
                body = status.json()
                state = body.get("status")
                if state in {"completed", "succeeded", "done"}:
                    url = body.get("video_url") or body.get("output")
                    if not url:
                        raise GenerationError(f"wan finished without video_url: {body}")
                    video = client.get(url, headers=self._headers())
                    video.raise_for_status()
                    out_path.write_bytes(video.content)
                    return out_path
                if state in {"failed", "error", "cancelled"}:
                    raise GenerationError(f"wan job {job_id} failed: {body}")
                time.sleep(self.poll_interval)
            raise GenerationError(f"wan job {job_id} timed out after {self.timeout}s")

    def metadata(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "endpoint": self.endpoint,
            "model": self.model,
            "fps": self.fps,
            "seconds": self.seconds,
        }


register_generator("wan", WanGenerator)

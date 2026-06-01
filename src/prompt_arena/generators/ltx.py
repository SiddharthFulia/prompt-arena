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


class LTXGenerator(BaseGenerator):
    """LTX-Video (Lightricks) adapter — comfy-style HTTP server."""

    name = "ltx"

    def __init__(
        self,
        endpoint: str = "http://localhost:8002",
        model: str = "ltx-video-2b",
        timeout: float = 300.0,
        poll_interval: float = 2.0,
        api_key: str | None = None,
        fps: int = 24,
        seconds: int = 4,
        height: int = 512,
        width: int = 768,
    ) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.poll_interval = poll_interval
        self.api_key = api_key
        self.fps = fps
        self.seconds = seconds
        self.height = height
        self.width = width

    def _headers(self) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def payload(self, prompt: str, **kwargs: Any) -> dict[str, Any]:
        return {
            "model": self.model,
            "prompt": prompt,
            "num_frames": int(self.fps * self.seconds),
            "fps": self.fps,
            "height": kwargs.get("height", self.height),
            "width": kwargs.get("width", self.width),
            "seed": kwargs.get("seed", -1),
        }

    def generate(self, prompt: str, out_path: Path, **kwargs: Any) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with httpx.Client(timeout=self.timeout) as client:
            try:
                submit = client.post(
                    f"{self.endpoint}/run",
                    json=self.payload(prompt, **kwargs),
                    headers=self._headers(),
                )
                submit.raise_for_status()
            except httpx.HTTPError as exc:
                raise GenerationError(f"ltx submit failed: {exc}") from exc

            body = submit.json()
            # LTX may return inline url or a poll job
            if "video" in body and isinstance(body["video"], str) and body["video"].startswith("http"):
                video = client.get(body["video"], headers=self._headers())
                video.raise_for_status()
                out_path.write_bytes(video.content)
                return out_path

            job_id = body.get("id")
            if not job_id:
                raise GenerationError(f"ltx submit returned no id/video: {body}")

            deadline = time.monotonic() + self.timeout
            while time.monotonic() < deadline:
                resp = client.get(
                    f"{self.endpoint}/jobs/{job_id}", headers=self._headers()
                )
                resp.raise_for_status()
                jb = resp.json()
                state = jb.get("status")
                if state == "completed":
                    url = jb.get("output_url") or jb.get("video")
                    video = client.get(url, headers=self._headers())
                    video.raise_for_status()
                    out_path.write_bytes(video.content)
                    return out_path
                if state in {"failed", "error"}:
                    raise GenerationError(f"ltx job {job_id}: {jb}")
                time.sleep(self.poll_interval)
            raise GenerationError(f"ltx job {job_id} timed out")

    def metadata(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "endpoint": self.endpoint,
            "model": self.model,
            "fps": self.fps,
            "seconds": self.seconds,
            "resolution": f"{self.width}x{self.height}",
        }


register_generator("ltx", LTXGenerator)

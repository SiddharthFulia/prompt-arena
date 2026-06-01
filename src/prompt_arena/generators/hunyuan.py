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


class HunyuanGenerator(BaseGenerator):
    """Tencent HunyuanVideo adapter over HTTP submit/poll/fetch."""

    name = "hunyuan"

    def __init__(
        self,
        endpoint: str = "http://localhost:8001",
        model: str = "hunyuan-video",
        timeout: float = 900.0,
        poll_interval: float = 6.0,
        api_key: str | None = None,
        steps: int = 50,
        cfg: float = 6.0,
        resolution: str = "720p",
    ) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.timeout = timeout
        self.poll_interval = poll_interval
        self.api_key = api_key
        self.steps = steps
        self.cfg = cfg
        self.resolution = resolution

    def _headers(self) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def payload(self, prompt: str, **kwargs: Any) -> dict[str, Any]:
        return {
            "model": self.model,
            "prompt": prompt,
            "negative_prompt": kwargs.get("negative_prompt", ""),
            "steps": kwargs.get("steps", self.steps),
            "cfg_scale": kwargs.get("cfg", self.cfg),
            "resolution": kwargs.get("resolution", self.resolution),
            "seed": kwargs.get("seed", -1),
        }

    def generate(self, prompt: str, out_path: Path, **kwargs: Any) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with httpx.Client(timeout=self.timeout) as client:
            try:
                submit = client.post(
                    f"{self.endpoint}/v1/video/generations",
                    json=self.payload(prompt, **kwargs),
                    headers=self._headers(),
                )
                submit.raise_for_status()
            except httpx.HTTPError as exc:
                raise GenerationError(f"hunyuan submit failed: {exc}") from exc

            job_id = submit.json().get("id")
            if not job_id:
                raise GenerationError("hunyuan submit returned no id")

            deadline = time.monotonic() + self.timeout
            while time.monotonic() < deadline:
                resp = client.get(
                    f"{self.endpoint}/v1/video/generations/{job_id}",
                    headers=self._headers(),
                )
                resp.raise_for_status()
                body = resp.json()
                state = body.get("status")
                if state == "succeeded":
                    url = body["data"][0]["url"]
                    video = client.get(url, headers=self._headers())
                    video.raise_for_status()
                    out_path.write_bytes(video.content)
                    return out_path
                if state in {"failed", "cancelled"}:
                    raise GenerationError(f"hunyuan job {job_id}: {body}")
                time.sleep(self.poll_interval)
            raise GenerationError(f"hunyuan job {job_id} timed out")

    def metadata(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "endpoint": self.endpoint,
            "model": self.model,
            "steps": self.steps,
            "cfg": self.cfg,
            "resolution": self.resolution,
        }


register_generator("hunyuan", HunyuanGenerator)

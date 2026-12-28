"""Unified BYO-key LLM & Vision LLM client (OpenRouter, OpenAI, Gemini) with JSON mode."""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from typing import Any

import httpx

from viral_pakuri.config import Settings, get_settings


def _strip_json_fences(text: str) -> str:
    text = text.strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if m:
        return m.group(1).strip()
    # Find outermost JSON object or array
    start_obj = text.find("{")
    start_arr = text.find("[")
    starts = [i for i in (start_obj, start_arr) if i != -1]
    if not starts:
        return text
    start = min(starts)
    end = max(text.rfind("}"), text.rfind("]"))
    if end > start:
        return text[start : end + 1]
    return text


def _encode_image_data_uri(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".") or "jpeg"
    if ext == "jpg":
        ext = "jpeg"
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/{ext};base64,{data}"


class LLMClient:
    """Thin async client supporting OpenRouter (default), OpenAI, and Google Gemini."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @property
    def available(self) -> bool:
        return self.settings.has_llm()

    def _provider(self) -> tuple[str, str, str]:
        if self.settings.openrouter_api_key:
            return (
                "openrouter",
                "https://openrouter.ai/api/v1/chat/completions",
                self.settings.openrouter_api_key,
            )
        if self.settings.openai_api_key:
            return (
                "openai",
                "https://api.openai.com/v1/chat/completions",
                self.settings.openai_api_key,
            )
        if self.settings.gemini_api_key:
            return (
                "gemini",
                "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                self.settings.gemini_api_key,
            )
        raise RuntimeError(
            "No LLM API key configured. Set OPENROUTER_API_KEY, OPENAI_API_KEY, or GEMINI_API_KEY."
        )

    def _resolve_model(self, provider: str, vision: bool = False) -> str:
        return (
            self.settings.resolved_vlm_model(provider)
            if vision
            else self.settings.resolved_llm_model(provider)
        )

    async def complete_text(
        self,
        system: str,
        user: str,
        images: list[Path] | None = None,
        json_mode: bool = False,
        temperature: float = 0.3,
        max_tokens: int = 4000,
    ) -> str:
        provider, endpoint, api_key = self._provider()
        model = self._resolve_model(provider, vision=bool(images))

        user_content: Any
        if images:
            parts: list[dict[str, Any]] = [{"type": "text", "text": user}]
            for img in images:
                if img.exists():
                    parts.append(
                        {
                            "type": "image_url",
                            "image_url": {"url": _encode_image_data_uri(img)},
                        }
                    )
            user_content = parts
        else:
            user_content = user

        payload: dict[str, Any] = {
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_content},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        if provider == "openrouter":
            headers["HTTP-Referer"] = "https://github.com/minsing-jin/viral-pakuri"
            headers["X-Title"] = "viral-pakuri"

        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    async def complete_json(
        self,
        system: str,
        user: str,
        images: list[Path] | None = None,
        temperature: float = 0.2,
        max_tokens: int = 4000,
    ) -> dict[str, Any]:
        raw = await self.complete_text(
            system=system + "\nReturn strictly valid JSON only.",
            user=user,
            images=images,
            json_mode=True,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        cleaned = _strip_json_fences(raw)
        return json.loads(cleaned)

    async def generate_image(
        self,
        prompt: str,
        out_path: Path,
        reference_image: Path | None = None,
    ) -> Path:
        """Generate a storyboard frame via OpenRouter multimodal image output model."""
        provider, endpoint, api_key = self._provider()
        if provider == "openai":
            model = self.settings.resolved_image_model("openai")
            async with httpx.AsyncClient(timeout=90.0) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/images/generations",
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                    json={"model": model, "prompt": prompt, "size": "1536x1024", "response_format": "b64_json"},
                )
                resp.raise_for_status()
                item = (resp.json().get("data") or [{}])[0]
                b64 = item.get("b64_json")
                if not b64:
                    raise RuntimeError(f"OpenAI image model {model} returned no image payload.")
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_bytes(base64.b64decode(b64))
                return out_path
        if provider != "openrouter":
            raise RuntimeError("Storyboard image generation supports OPENROUTER_API_KEY or OPENAI_API_KEY.")

        model = self.settings.resolved_image_model(provider)
        if reference_image and reference_image.exists():
            user_content: Any = [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": _encode_image_data_uri(reference_image)}},
            ]
        else:
            user_content = prompt

        payload = {
            "model": model,
            "modalities": ["image", "text"],
            "messages": [{"role": "user", "content": user_content}],
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/minsing-jin/viral-pakuri",
            "X-Title": "viral-pakuri-storyboard",
        }
        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()

        msg = (data.get("choices") or [{}])[0].get("message", {})
        images = msg.get("images") or []
        data_url = None
        if images and isinstance(images[0], dict):
            data_url = (images[0].get("image_url") or {}).get("url")
        if not data_url:
            raise RuntimeError(f"Image model {model} returned no image payload.")

        if data_url.startswith("data:image/"):
            _, b64 = data_url.split(",", 1)
            raw_bytes = base64.b64decode(b64)
        else:
            async with httpx.AsyncClient(timeout=30.0) as dl:
                r2 = await dl.get(data_url)
                r2.raise_for_status()
                raw_bytes = r2.content

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(raw_bytes)
        return out_path

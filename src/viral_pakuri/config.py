"""Configuration and environment settings for viral-pakuri."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROVIDER_DEFAULT_LLM: dict[str, str] = {
    "openrouter": "google/gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "gemini": "gemini-2.5-flash",
}

PROVIDER_DEFAULT_VLM: dict[str, str] = {
    "openrouter": "google/gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "gemini": "gemini-2.5-flash",
}

PROVIDER_DEFAULT_IMAGE: dict[str, str] = {
    "openrouter": "google/gemini-2.5-flash-image",
    "openai": "gpt-image-1",
    "gemini": "imagen-3.0-generate-002",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM / VLM BYO keys (OpenRouter, OpenAI, or Google Gemini — model-agnostic)
    openrouter_api_key: str | None = Field(default=None, alias="OPENROUTER_API_KEY")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")

    # Optional explicit model overrides; when unset, auto-selects sensible defaults per provider
    llm_model: str | None = Field(default=None, alias="PAKURI_LLM_MODEL")
    vlm_model: str | None = Field(default=None, alias="PAKURI_VLM_MODEL")
    image_model: str | None = Field(default=None, alias="PAKURI_IMAGE_MODEL")

    # Optional platform API keys (keyless direct adapters work without these)
    youtube_api_key: str | None = Field(default=None, alias="YOUTUBE_API_KEY")
    twitterapi_io_key: str | None = Field(default=None, alias="TWITTERAPI_IO_KEY")
    x_bearer_token: str | None = Field(default=None, alias="X_BEARER_TOKEN")
    reddit_client_id: str | None = Field(default=None, alias="REDDIT_CLIENT_ID")
    reddit_client_secret: str | None = Field(default=None, alias="REDDIT_CLIENT_SECRET")
    reddit_user_agent: str = Field(
        default="viral-pakuri/0.1 (local-first content research cli)",
        alias="REDDIT_USER_AGENT",
    )
    apify_token: str | None = Field(default=None, alias="APIFY_TOKEN")

    # Optional container sandbox (local by default; set "docker" or "auto" for cloud multi-tenant hosting)
    sandbox_mode: str = Field(default="local", alias="PAKURI_SANDBOX")  # local | auto | docker
    sandbox_image: str = Field(
        default="viral-pakuri-sandbox:latest", alias="PAKURI_SANDBOX_IMAGE"
    )

    # External binaries & workspace
    rea_video_bin: str | None = Field(default=None, alias="REA_VIDEO_BIN")
    workspace_dir: Path = Field(default=Path("./runs"), alias="PAKURI_WORKSPACE")

    def active_provider(self) -> str | None:
        if self.openrouter_api_key:
            return "openrouter"
        if self.openai_api_key:
            return "openai"
        if self.gemini_api_key:
            return "gemini"
        return None

    def resolved_llm_model(self, provider: str | None = None) -> str:
        prov = provider or self.active_provider() or "openrouter"
        explicit = (self.llm_model or "").strip()
        if explicit:
            if prov == "openai" and "/" in explicit:
                return PROVIDER_DEFAULT_LLM["openai"]
            if prov == "gemini" and "/" in explicit:
                return explicit.split("/", 1)[1]
            return explicit
        return PROVIDER_DEFAULT_LLM.get(prov, PROVIDER_DEFAULT_LLM["openrouter"])

    def resolved_vlm_model(self, provider: str | None = None) -> str:
        prov = provider or self.active_provider() or "openrouter"
        explicit = (self.vlm_model or self.llm_model or "").strip()
        if explicit:
            if prov == "openai" and "/" in explicit:
                return PROVIDER_DEFAULT_VLM["openai"]
            if prov == "gemini" and "/" in explicit:
                return explicit.split("/", 1)[1]
            return explicit
        return PROVIDER_DEFAULT_VLM.get(prov, PROVIDER_DEFAULT_VLM["openrouter"])

    def resolved_image_model(self, provider: str | None = None) -> str:
        prov = provider or self.active_provider() or "openrouter"
        explicit = (self.image_model or "").strip()
        if explicit:
            if prov == "openai" and "/" in explicit:
                return PROVIDER_DEFAULT_IMAGE["openai"]
            if prov == "gemini" and "/" in explicit:
                return explicit.split("/", 1)[1]
            return explicit
        return PROVIDER_DEFAULT_IMAGE.get(prov, PROVIDER_DEFAULT_IMAGE["openrouter"])

    def resolve_workspace(self) -> Path:
        path = self.workspace_dir.expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    def find_ffmpeg(self) -> str:
        for candidate in (
            shutil.which("ffmpeg"),
            str(Path.home() / ".local" / "bin" / "ffmpeg"),
        ):
            if candidate and Path(candidate).exists():
                return candidate
        try:
            import imageio_ffmpeg

            return imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            return "ffmpeg"

    def find_ffprobe(self) -> str:
        for candidate in (
            shutil.which("ffprobe"),
            str(Path.home() / ".local" / "bin" / "ffprobe"),
        ):
            if candidate and Path(candidate).exists():
                return candidate
        return "ffprobe"

    def find_rea_video(self) -> str | None:
        if self.rea_video_bin and Path(self.rea_video_bin).exists():
            return self.rea_video_bin
        venv_bin = Path(sys.executable).parent / "rea-video"
        if venv_bin.exists():
            return str(venv_bin)
        return shutil.which("rea-video")

    def has_llm(self) -> bool:
        return self.active_provider() is not None

    def env_with_local_bin(self) -> dict[str, str]:
        env = dict(os.environ)
        local_bin = str(Path.home() / ".local" / "bin")
        if local_bin not in env.get("PATH", ""):
            env["PATH"] = f"{local_bin}:{env.get('PATH', '')}"
        return env


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings

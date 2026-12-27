"""Configuration and environment settings for viral-pakuri."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM / VLM BYO keys
    openrouter_api_key: str | None = Field(default=None, alias="OPENROUTER_API_KEY")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    llm_model: str = Field(default="google/gemini-4-neon", alias="PAKURI_LLM_MODEL")
    vlm_model: str = Field(default="google/gemini-4-neon", alias="PAKURI_VLM_MODEL")
    image_model: str = Field(default="google/gemini-3.1-flash-image", alias="PAKURI_IMAGE_MODEL")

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

    # Isolated container sandbox for untrusted video URL ingestion & CV
    sandbox_mode: str = Field(default="auto", alias="PAKURI_SANDBOX")  # auto | docker | local
    sandbox_image: str = Field(
        default="viral-pakuri-sandbox:latest", alias="PAKURI_SANDBOX_IMAGE"
    )

    # External binaries & workspace
    rea_video_bin: str | None = Field(default=None, alias="REA_VIDEO_BIN")
    workspace_dir: Path = Field(default=Path("./runs"), alias="PAKURI_WORKSPACE")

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
        return bool(self.openrouter_api_key or self.openai_api_key or self.gemini_api_key)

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

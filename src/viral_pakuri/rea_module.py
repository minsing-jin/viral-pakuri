"""Pluggable `rea-video` module adapter for viral-pakuri.

Integrates JuneYaooo/rea-video (Apache-2.0) as a clean, optional module:
- Zero hard dependency: viral-pakuri runs without `rea-video`; installing it
  (`uv pip install --no-deps git+https://github.com/JuneYaooo/rea-video.git`)
  unlocks shot-by-shot live/AI/3D/code-render classification, production plan,
  and interactive `report.html`.
- Automatically bridges viral-pakuri's OpenRouter (`google/gemini-4-neon`) or
  Gemini/OpenAI credentials into `REA_VLM_*` environment variables.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from viral_pakuri.config import Settings, get_settings
from viral_pakuri.models import VideoDissection


def _resolve_rea_bin(settings: Settings) -> str | None:
    if settings.rea_video_bin and Path(settings.rea_video_bin).exists():
        return settings.rea_video_bin
    # Check active virtualenv bin directory first
    venv_bin = Path(sys.executable).parent / "rea-video"
    if venv_bin.exists():
        return str(venv_bin)
    return shutil.which("rea-video")


def _normalize_label(raw: str | None) -> str:
    if not raw:
        return "live_action"
    s = str(raw).strip().lower()
    mapping = {
        "live": "live_action",
        "live_action": "live_action",
        "ai": "ai_video",
        "ai_video": "ai_video",
        "ai_generated": "ai_video",
        "cg_3d": "cg_3d",
        "3d": "cg_3d",
        "code_render": "code_render",
        "code": "code_render",
        "still_motion": "still_motion",
        "screen_capture": "screen_capture",
        "screen": "screen_capture",
        "avatar": "avatar",
    }
    return mapping.get(s, s)


class ReaVideoModule:
    """Modular wrapper around the optional `rea-video` CLI."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    @property
    def bin_path(self) -> str | None:
        return _resolve_rea_bin(self.settings)

    @property
    def installed(self) -> bool:
        return self.bin_path is not None

    def _build_env(self, use_vlm: bool) -> dict[str, str]:
        env = self.settings.env_with_local_bin()
        if not use_vlm:
            return env
        # Prefer OpenRouter (e.g. google/gemini-4-neon) if configured
        or_key = self.settings.openrouter_api_key or os.getenv("OPENROUTER_API_KEY")
        oa_key = self.settings.openai_api_key or os.getenv("OPENAI_API_KEY")
        gem_key = self.settings.gemini_api_key or os.getenv("GEMINI_API_KEY")

        if or_key:
            env["REA_VLM_BASE_URL"] = "https://openrouter.ai/api/v1"
            env["REA_VLM_API_KEY"] = or_key
            env["REA_VLM_MODEL"] = self.settings.resolved_vlm_model("openrouter")
            env["REA_VLM_MEDIA"] = "frames"
            env["REA_VLM_REASONING_EFFORT"] = "low"
        elif oa_key:
            env["REA_VLM_BASE_URL"] = "https://api.openai.com/v1"
            env["REA_VLM_API_KEY"] = oa_key
            env["REA_VLM_MODEL"] = self.settings.resolved_vlm_model("openai")
            env["REA_VLM_MEDIA"] = "frames"
        elif gem_key:
            env["GEMINI_API_KEY"] = gem_key
        return env

    def run_sync(
        self,
        video_path: Path,
        package_dir: Path,
        *,
        use_vlm: bool = False,
        lang: str = "en",
        max_vlm_shots: int = 4,
        workers: int = 4,
        timeout_s: int = 240,
    ) -> dict[str, Any]:
        rea_bin = self.bin_path
        if not rea_bin:
            raise RuntimeError(
                "rea-video module is not installed. Install with: "
                "uv pip install --no-deps git+https://github.com/JuneYaooo/rea-video.git"
            )
        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        rea_out = package_dir / "rea_raw"
        rea_out.mkdir(parents=True, exist_ok=True)
        breakdown_path = rea_out / "breakdown.json"
        if breakdown_path.exists() and not use_vlm:
            breakdown = json.loads(breakdown_path.read_text(encoding="utf-8"))
            summary = breakdown.get("summary") or {}
            report_html = rea_out / "report.html"
            return {
                "breakdown": breakdown,
                "verdict": str(summary.get("verdict") or ""),
                "confidence": round(float(summary.get("confidence") or 0.0), 3),
                "production_plan": str(summary.get("production") or ""),
                "production_mix": list(summary.get("production_mix") or []),
                "report_rel_path": "rea_raw/report.html" if report_html.exists() else None,
                "vlm_used": False,
            }
        rea_lang = "zh" if lang.lower().startswith("zh") else "en"

        cmd = [
            rea_bin,
            "--lang",
            rea_lang,
            "decompose",
            str(video_path),
            "-o",
            str(rea_out),
            "--workers",
            str(max(1, workers)),
            "--no-stems",
            "--no-ocr",
            "--no-asr",
            "--no-speakers",
            "--no-packaging",
            "--no-survey",
            "--no-moments",
        ]
        if use_vlm and self.settings.has_llm():
            cmd.extend(["--vlm", "--no-whole", "--max-vlm-shots", str(max(1, max_vlm_shots))])
        else:
            cmd.append("--no-vlm")
            use_vlm = False

        proc = subprocess.run(
            cmd,
            env=self._build_env(use_vlm=use_vlm),
            timeout=timeout_s,
            check=False,
            capture_output=True,
            text=True,
        )
        breakdown_path = rea_out / "breakdown.json"
        if not breakdown_path.exists():
            stderr_tail = (proc.stderr or proc.stdout or "")[-600:]
            raise RuntimeError(f"rea-video did not produce breakdown.json (rc={proc.returncode}): {stderr_tail}")

        breakdown = json.loads(breakdown_path.read_text(encoding="utf-8"))
        summary = breakdown.get("summary") or {}
        report_html = rea_out / "report.html"
        return {
            "breakdown": breakdown,
            "verdict": str(summary.get("verdict") or ""),
            "confidence": round(float(summary.get("confidence") or 0.0), 3),
            "production_plan": str(summary.get("production") or ""),
            "production_mix": list(summary.get("production_mix") or []),
            "report_rel_path": "rea_raw/report.html" if report_html.exists() else None,
            "vlm_used": use_vlm,
        }

    async def enrich_dissection(
        self,
        dissection: VideoDissection,
        *,
        package_dir: Path | None = None,
        use_vlm: bool = False,
        lang: str = "en",
        max_vlm_shots: int = 4,
    ) -> VideoDissection:
        """Run `rea-video` on an existing dissection and merge verdicts into shots."""
        pkg = package_dir if (package_dir and package_dir.exists()) else Path(dissection.package_dir)
        video_path = pkg / "source.mp4"
        if not video_path.exists():
            video_path = Path(dissection.source_file)
        package_dir = pkg

        res = await asyncio.to_thread(
            self.run_sync,
            video_path,
            package_dir,
            use_vlm=use_vlm,
            lang=lang,
            max_vlm_shots=max_vlm_shots,
        )
        dissection.rea_video_used = True
        dissection.rea_verdict = res["verdict"]
        dissection.rea_confidence = res["confidence"]
        dissection.rea_production_plan = res["production_plan"]
        dissection.rea_production_mix = res["production_mix"]
        dissection.rea_report_path = res["report_rel_path"]
        dissection.rea_vlm_used = bool(res["vlm_used"])

        # Align rea-video shot classifications onto viral-pakuri shots by max timestamp overlap
        rea_shots = list((res["breakdown"] or {}).get("shots") or [])
        if rea_shots and dissection.shots:
            for s in dissection.shots:
                best = None
                best_overlap = 0.0
                for rs in rea_shots:
                    rs_s = float(rs.get("start") or 0.0)
                    rs_e = float(rs.get("end") or rs_s)
                    ov = max(0.0, min(s.end_s, rs_e) - max(s.start_s, rs_s))
                    if ov > best_overlap:
                        best_overlap = ov
                        best = rs
                if best is not None:
                    base = best.get("base") if isinstance(best.get("base"), dict) else {}
                    det = best.get("deterministic") if isinstance(best.get("deterministic"), dict) else {}
                    vlm_d = best.get("vlm") if isinstance(best.get("vlm"), dict) else {}
                    label = vlm_d.get("label") or base.get("label") or det.get("label")
                    conf = vlm_d.get("confidence") or base.get("confidence") or det.get("confidence")
                    if label:
                        s.made_method = _normalize_label(label)
                    if conf is not None:
                        try:
                            s.made_confidence = round(float(conf), 3)
                        except (TypeError, ValueError):
                            pass

        return dissection

"""Entrypoint executed INSIDE the isolated Docker sandbox container.

Performs Stage 1 only (untrusted URL download via yt-dlp + local CV/editast/scenedetect/OpenCV
measurement + contact sheet generation). Never receives LLM API keys or host filesystem access.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from viral_pakuri.config import Settings
from viral_pakuri.dissector import VideoDissector
from viral_pakuri.storage import WorkspaceStore


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python -m viral_pakuri.sandbox_worker '<json_payload>'", file=sys.stderr)
        return 2

    payload = json.loads(sys.argv[1])
    source: str = payload["source"]
    slug: str = payload["slug"]
    title_override: str | None = payload.get("title_override")
    platform: str = payload.get("platform", "unknown")

    out_dir = Path(os.environ.get("PAKURI_SANDBOX_OUT", "/work/out")).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    # Sandbox has no LLM keys intentionally; run deterministic Stage 1 CV/download only
    settings = Settings(workspace_dir=Path("/tmp/pakuri-ws"))
    store = WorkspaceStore(Path("/tmp/pakuri-ws"))
    dissector = VideoDissector(settings=settings, store=store)

    is_url = source.startswith("http://") or source.startswith("https://")
    video_id: str | None = None
    if is_url:
        video_path, dl_title, video_id = dissector._download_video(source, out_dir)
        title = title_override or dl_title
        source_url: str | None = source
    else:
        video_path = Path(source).resolve()
        if not video_path.exists():
            raise FileNotFoundError(f"Input file not mounted in sandbox: {video_path}")
        title = title_override or video_path.stem
        source_url = None

    transcript, segments = dissector._fetch_transcript(source_url, video_id)
    dissection, timeline_json, hook_sheet, timeline_sheet = dissector._measure_video_sync(
        video_path=video_path,
        package_dir=out_dir,
        slug=slug,
        title=title,
        source_url=source_url,
        platform=platform,
        transcript=transcript,
        transcript_segments=segments,
    )

    # Persist Stage 1 handoff bundle for host Stage 2 VLM + VIDEO.md writer
    handoff = {
        "dissection": dissection.model_dump(),
        "timeline_json": timeline_json,
        "hook_sheet_rel": "frames/hook_sheet.jpg" if hook_sheet and hook_sheet.exists() else None,
        "timeline_sheet_rel": (
            "frames/timeline_sheet.jpg" if timeline_sheet and timeline_sheet.exists() else None
        ),
    }
    (out_dir / ".sandbox_stage1.json").write_text(
        json.dumps(handoff, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({"ok": True, "slug": slug, "shots": dissection.shot_count}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Composite a founder talking-head clip over the recorded 1080p live screen demo
(PiP rounded-corner bubble in bottom-right + broadcast loudness normalization).

Usage:
    # Option A: Single continuous founder explanation over the live demo (PiP)
    uv run python scripts/compose_founder_demo.py \
        --screen demo/viral-pakuri-live-screen.mp4 \
        --founder /path/to/founder_clip.mp4 \
        --out demo/viral-pakuri-final-launch.mp4

    # Option B: Full-screen founder cold-open hook (first N seconds), then PiP over live demo
    uv run python scripts/compose_founder_demo.py \
        --screen demo/viral-pakuri-live-screen.mp4 \
        --founder /path/to/founder_clip.mp4 \
        --hook-full-s 5.0 \
        --out demo/viral-pakuri-final-launch.mp4
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


def _ffmpeg() -> str:
    local = Path.home() / ".local" / "bin" / "ffmpeg"
    return str(local) if local.exists() else (shutil.which("ffmpeg") or "ffmpeg")


def compose_pip(
    screen_path: Path,
    founder_path: Path,
    out_path: Path,
    *,
    hook_full_s: float = 0.0,
    pip_size: int = 340,
    margin: int = 34,
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ff = _ffmpeg()

    if hook_full_s <= 0:
        # Pure PiP: Founder circular/rounded bubble bottom-right over 1920x1080 live screen demo
        # Uses founder's audio track with broadcast EBU R128 loudness normalization
        fc = (
            f"[0:v]scale=1920:1080:force_original_aspect_ratio=decrease,"
            f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#fafafa,fps=30,format=yuv420p[bg];"
            f"[1:v]fps=30,crop='min(iw,ih)':'min(iw,ih)',scale={pip_size}:{pip_size},format=rgba,"
            f"geq=lum='p(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':"
            f"a='if(lte(hypot(X-{pip_size/2},Y-{pip_size/2}),{pip_size/2 - 4}),255,0)'[pip];"
            f"[bg][pip]overlay=W-w-{margin}:H-h-{margin}:shortest=1[vout];"
            f"[1:a]loudnorm=I=-15:TP=-1.5:LRA=9[aout]"
        )
    else:
        # Cold-open full-screen founder for hook_full_s, then instant cut to Live Screen + PiP founder!
        fc = (
            f"[1:v]fps=30,split=2[f_full_in][f_pip_in];"
            f"[f_full_in]trim=0:{hook_full_s},setpts=PTS-STARTPTS,"
            f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,format=yuv420p[v_hook];"
            f"[0:v]scale=1920:1080:force_original_aspect_ratio=decrease,"
            f"pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#fafafa,fps=30,format=yuv420p[bg];"
            f"[f_pip_in]trim=start={hook_full_s},setpts=PTS-STARTPTS,"
            f"crop='min(iw,ih)':'min(iw,ih)',scale={pip_size}:{pip_size},format=rgba,"
            f"geq=lum='p(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':"
            f"a='if(lte(hypot(X-{pip_size/2},Y-{pip_size/2}),{pip_size/2 - 4}),255,0)'[pip];"
            f"[bg][pip]overlay=W-w-{margin}:H-h-{margin}:shortest=1[v_body];"
            f"[v_hook][v_body]concat=n=2:v=1:a=0[vout];"
            f"[1:a]loudnorm=I=-15:TP=-1.5:LRA=9[aout]"
        )

    cmd = [
        ff,
        "-y",
        "-i", str(screen_path),
        "-i", str(founder_path),
        "-filter_complex", fc,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-shortest",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    print(f"Composed final launch video -> {out_path}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--screen", required=True, help="Recorded 1080p live screen demo MP4")
    ap.add_argument("--founder", required=True, help="Founder talking-head video clip")
    ap.add_argument("--out", default="demo/viral-pakuri-final-launch.mp4")
    ap.add_argument("--hook-full-s", type=float, default=5.0, help="Seconds of full-screen founder hook before PiP")
    ap.add_argument("--pip-size", type=int, default=340, help="Circular PiP diameter in pixels")
    args = ap.parse_args()
    compose_pip(
        Path(args.screen),
        Path(args.founder),
        Path(args.out),
        hook_full_s=args.hook_full_s,
        pip_size=args.pip_size,
    )


if __name__ == "__main__":
    main()

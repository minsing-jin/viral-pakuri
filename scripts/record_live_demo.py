"""Record a crisp 1080p 30fps live screen-capture demo of the running Viral Pakuri Web Studio
(connected to OpenRouter google/gemini-4-neon + modular rea-video) using real Google Chrome
inside Xvfb + Chrome DevTools Protocol + FFmpeg x11grab.

Usage:
    uv run python scripts/record_live_demo.py --out demo/viral-pakuri-live-screen.mp4
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import signal
import subprocess
import time
from pathlib import Path

import httpx
import websockets


CURSOR_JS = r"""
(() => {
  if (window.__vpCursor) return;
  const el = document.createElement('div');
  el.id = '__vp-cursor';
  el.style.cssText = [
    'position:fixed', 'left:-100px', 'top:-100px', 'width:22px', 'height:22px',
    'border-radius:50%', 'pointer-events:none', 'z-index:2147483647',
    'transform:translate(-50%,-50%)', 'background:rgba(225,29,72,0.22)',
    'border:2.5px solid #e11d48', 'box-shadow:0 3px 12px rgba(225,29,72,0.35)',
    'transition:width .12s,height .12s,background .12s'
  ].join(';');
  document.body.appendChild(el);
  window.__vpCursor = el;
  window.__vpMove = (x, y) => { el.style.left = x + 'px'; el.style.top = y + 'px'; };
  window.__vpPulse = (x, y) => {
    const r = document.createElement('div');
    r.style.cssText = [
      'position:fixed', `left:${x}px`, `top:${y}px`, 'width:12px', 'height:12px',
      'border-radius:50%', 'pointer-events:none', 'z-index:2147483646',
      'transform:translate(-50%,-50%)', 'border:2.5px solid #e11d48',
      'opacity:0.95', 'transition:all .42s cubic-bezier(.16,1,.3,1)'
    ].join(';');
    document.body.appendChild(r);
    requestAnimationFrame(() => {
      r.style.width = '54px';
      r.style.height = '54px';
      r.style.opacity = '0';
    });
    setTimeout(() => r.remove(), 460);
  };
})();
"""


class CDPClient:
    def __init__(self, ws_url: str) -> None:
        self.ws_url = ws_url
        self._id = 0
        self.ws = None
        self.cx = 960.0
        self.cy = 540.0

    async def __aenter__(self) -> "CDPClient":
        self.ws = await websockets.connect(self.ws_url, max_size=16 * 1024 * 1024)
        await self.send("Page.enable")
        await self.send("Runtime.enable")
        return self

    async def __aexit__(self, *args) -> None:
        if self.ws:
            await self.ws.close()

    async def send(self, method: str, params: dict | None = None) -> dict:
        self._id += 1
        cid = self._id
        await self.ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            raw = await self.ws.recv()
            msg = json.loads(raw)
            if msg.get("id") == cid:
                return msg.get("result") or {}

    async def eval(self, expr: str):
        res = await self.send(
            "Runtime.evaluate",
            {"expression": expr, "returnByValue": True, "awaitPromise": True},
        )
        return (res.get("result") or {}).get("value")

    async def move_to(self, tx: float, ty: float, duration: float = 0.65) -> None:
        steps = max(12, int(duration * 30))
        sx, sy = self.cx, self.cy
        for i in range(1, steps + 1):
            t = i / steps
            # cubic ease-in-out
            e = 4 * t * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 3) / 2
            x = sx + (tx - sx) * e
            y = sy + (ty - sy) * e
            await self.send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y})
            await self.eval(f"window.__vpMove && window.__vpMove({x:.1f}, {y:.1f})")
            await asyncio.sleep(duration / steps)
        self.cx, self.cy = tx, ty

    async def click_selector(self, selector: str, move_dur: float = 0.6) -> bool:
        pt = await self.eval(
            f"""(() => {{
              const el = document.querySelector({json.dumps(selector)});
              if (!el) return null;
              el.scrollIntoView({{ behavior: 'smooth', block: 'center', inline: 'center' }});
              const r = el.getBoundingClientRect();
              return {{ x: r.left + r.width / 2, y: r.top + r.height / 2 }};
            }})()"""
        )
        if not pt:
            return False
        await asyncio.sleep(0.25)
        # Re-read rect after smooth scroll settles
        pt = await self.eval(
            f"""(() => {{
              const el = document.querySelector({json.dumps(selector)});
              if (!el) return null;
              const r = el.getBoundingClientRect();
              return {{ x: r.left + r.width / 2, y: r.top + r.height / 2 }};
            }})()"""
        )
        if not pt:
            return False
        await self.move_to(pt["x"], pt["y"], duration=move_dur)
        await self.eval(f"window.__vpPulse && window.__vpPulse({pt['x']:.1f}, {pt['y']:.1f})")
        await self.send(
            "Input.dispatchMouseEvent",
            {"type": "mousePressed", "x": pt["x"], "y": pt["y"], "button": "left", "clickCount": 1},
        )
        await asyncio.sleep(0.06)
        await self.send(
            "Input.dispatchMouseEvent",
            {"type": "mouseReleased", "x": pt["x"], "y": pt["y"], "button": "left", "clickCount": 1},
        )
        return True

    async def smooth_scroll(self, target_y: int, duration: float = 0.8) -> None:
        start_y = float(await self.eval("window.scrollY") or 0)
        steps = max(12, int(duration * 30))
        for i in range(1, steps + 1):
            t = i / steps
            e = 4 * t * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 3) / 2
            y = start_y + (target_y - start_y) * e
            await self.eval(f"window.scrollTo(0, {y:.1f})")
            await asyncio.sleep(duration / steps)


async def choreograph(ws_url: str, url: str) -> None:
    async with CDPClient(ws_url) as cdp:
        # Prepare page before recording starts? We navigate and wait cleanly first!
        await cdp.send("Page.navigate", {"url": url})
        await asyncio.sleep(2.2)
        await cdp.eval(CURSOR_JS)
        # Ensure Korean UI for Korean founder narration
        lang = await cdp.eval("document.documentElement.lang")
        if lang != "ko":
            await cdp.click_selector("#lang-toggle", move_dur=0.2)
            await asyncio.sleep(0.5)
        await cdp.eval("window.scrollTo(0, 0)")
        await asyncio.sleep(0.4)


async def run_recording(url: str, out_path: Path, display: str = ":99", port: int = 9223) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    profile_dir = Path("/tmp/viral-pakuri-chrome-demo")
    if profile_dir.exists():
        subprocess.run(["rm", "-rf", str(profile_dir)], check=False)
    profile_dir.mkdir(parents=True, exist_ok=True)

    xvfb = subprocess.Popen(
        ["Xvfb", display, "-screen", "0", "1920x1080x24", "-ac"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    chrome = None
    ff = None
    try:
        time.sleep(1.0)
        env = dict(os.environ, DISPLAY=display)
        chrome = subprocess.Popen(
            [
                "google-chrome",
                f"--remote-debugging-port={port}",
                f"--user-data-dir={profile_dir}",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu-sandbox",
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-infobars",
                "--kiosk",
                "--window-position=0,0",
                "--window-size=1920,1080",
                "--force-device-scale-factor=1.25",
                url,
            ],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        # Wait for CDP target
        ws_url = None
        for _ in range(40):
            try:
                r = httpx.get(f"http://127.0.0.1:{port}/json/list", timeout=1.0)
                pages = [p for p in r.json() if p.get("type") == "page"]
                if pages:
                    ws_url = pages[0]["webSocketDebuggerUrl"]
                    break
            except Exception:
                pass
            time.sleep(0.25)
        if not ws_url:
            raise RuntimeError("Chrome CDP did not become ready")

        # Wait for app hydration + switch to KO before starting ffmpeg
        async with CDPClient(ws_url) as cdp:
            await asyncio.sleep(2.5)
            await cdp.eval(CURSOR_JS)
            lang = await cdp.eval("document.documentElement.lang")
            if lang != "ko":
                await cdp.eval("document.querySelector('#lang-toggle')?.click()")
                await asyncio.sleep(0.6)
            await cdp.eval("window.scrollTo(0, 0)")
            await asyncio.sleep(0.5)

            # START 1080p 30fps LIVE CAPTURE!
            ffmpeg_bin = str(Path.home() / ".local" / "bin" / "ffmpeg")
            if not Path(ffmpeg_bin).exists():
                ffmpeg_bin = "ffmpeg"
            ff = subprocess.Popen(
                [
                    ffmpeg_bin,
                    "-y",
                    "-f", "x11grab",
                    "-framerate", "30",
                    "-video_size", "1920x1080",
                    "-i", f"{display}.0",
                    "-c:v", "libx264",
                    "-preset", "fast",
                    "-crf", "17",
                    "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart",
                    str(out_path),
                ],
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            await asyncio.sleep(0.4)

            # --- SCENE 1 (0:00 - 0:08): Step 1 Find — 507x Outliers + Hall of Fame Best Cases ---
            await cdp.move_to(380, 520, duration=0.7)
            await asyncio.sleep(1.6)
            await cdp.click_selector('[data-fmode="best"]', move_dur=0.65)
            await asyncio.sleep(1.5)
            await cdp.smooth_scroll(260, duration=0.9)
            await cdp.move_to(460, 560, duration=0.6)
            await asyncio.sleep(1.4)
            await cdp.smooth_scroll(0, duration=0.5)

            # --- SCENE 2 (0:08 - 0:20): Step 2 Analyze — Live Video X-Ray + rea-video Module ---
            await cdp.click_selector('.steps [data-step="analyze"]', move_dur=0.6)
            await asyncio.sleep(1.1)
            await cdp.click_selector('#btn-play', move_dur=0.55)
            await asyncio.sleep(2.6)
            # Click along color barcode to scrub shots live
            await cdp.click_selector('.b-seg[data-shot="4"]', move_dur=0.5)
            await asyncio.sleep(1.5)
            await cdp.click_selector('#btn-play', move_dur=0.4)
            # Scroll down to showcase modular rea-video Verdict Card + shot badges
            await cdp.smooth_scroll(320, duration=0.9)
            await cdp.move_to(1120, 540, duration=0.7)
            await asyncio.sleep(2.2)
            await cdp.smooth_scroll(0, duration=0.5)

            # --- SCENE 3 (0:20 - 0:32): Step 3 Storyboard — OpenRouter Neon Horizontal Filmstrip + Hook A/B Swap ---
            await cdp.click_selector('.steps [data-step="script"]', move_dur=0.6)
            await asyncio.sleep(1.3)
            await cdp.smooth_scroll(200, duration=0.7)
            await asyncio.sleep(1.2)
            # Live Modular Hook swap: HOOK A -> HOOK B!
            await cdp.click_selector('[data-apply-hook="1"]', move_dur=0.6)
            await asyncio.sleep(1.6)
            # Click Scene #03 in horizontal filmstrip -> Inspector focuses on #03!
            await cdp.click_selector('.fs-card[data-sel-beat="2"]', move_dur=0.65)
            await asyncio.sleep(1.7)
            # Click back to Scene #01
            await cdp.click_selector('.fs-card[data-sel-beat="0"]', move_dur=0.55)
            await asyncio.sleep(0.9)

            # --- SCENE 4 (0:32 - 0:41): 30s Animatic Cinema Preview ---
            await cdp.click_selector('[data-act="open-animatic"]', move_dur=0.6)
            await asyncio.sleep(4.2)
            # Advance to next scene inside Animatic
            await cdp.click_selector('[data-anim-step="1"]', move_dur=0.45)
            await asyncio.sleep(2.5)
            await cdp.click_selector('[data-act="close-animatic"]', move_dur=0.45)
            await asyncio.sleep(0.6)

            # --- SCENE 5 (0:41 - 0:48): Separated [론칭 전략] Tab ---
            await cdp.click_selector('[data-sbtab="launch"]', move_dur=0.6)
            await asyncio.sleep(1.6)
            await cdp.smooth_scroll(340, duration=1.0)
            await asyncio.sleep(2.2)
            await cdp.smooth_scroll(720, duration=0.9)
            await asyncio.sleep(1.6)

            # Gracefully stop ffmpeg so MP4 moov atom finalizes cleanly
            if ff and ff.stdin:
                ff.stdin.write(b"q\n")
                ff.stdin.flush()
                ff.wait(timeout=15)
                ff = None
    finally:
        if ff is not None:
            ff.send_signal(signal.SIGINT)
            try:
                ff.wait(timeout=8)
            except Exception:
                ff.kill()
        if chrome is not None:
            chrome.terminate()
            try:
                chrome.wait(timeout=5)
            except Exception:
                chrome.kill()
        xvfb.terminate()
        try:
            xvfb.wait(timeout=5)
        except Exception:
            xvfb.kill()
        subprocess.run(["rm", "-rf", str(profile_dir)], check=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8765/")
    ap.add_argument("--out", default="demo/viral-pakuri-live-screen.mp4")
    args = ap.parse_args()
    asyncio.run(run_recording(args.url, Path(args.out)))
    p = Path(args.out)
    print(f"Recorded {p} ({p.stat().st_size / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    main()

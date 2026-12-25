"""Two-stage video dissection engine integrating `editast`, `scenedetect`, OpenCV CV telemetry,
optional `rea-video`, Vision LLM semantics, and official `videomd: 1` output.
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import subprocess
from collections import Counter
from pathlib import Path
from statistics import median
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw
import yt_dlp

from viral_pakuri.config import Settings, get_settings
from viral_pakuri.llm import LLMClient
from viral_pakuri.models import (
    CameraMotionMetrics,
    ColorSwatch,
    FramingMetrics,
    HookBreakdown,
    PersonBox,
    ShotAnalysis,
    ShotLookMetrics,
    VideoDissection,
)
from viral_pakuri.storage import WorkspaceStore, slugify
from viral_pakuri.sandbox import SandboxRunner
from viral_pakuri.videomd_writer import write_videomd_package


def _aspect_label(w: int, h: int) -> str:
    if w <= 0 or h <= 0:
        return "16:9"
    r = w / h
    if abs(r - 9 / 16) < 0.08:
        return "9:16"
    if abs(r - 16 / 9) < 0.08:
        return "16:9"
    if abs(r - 1.0) < 0.08:
        return "1:1"
    if abs(r - 4 / 5) < 0.08:
        return "4:5"
    if abs(r - 4 / 3) < 0.08:
        return "4:3"
    g = math.gcd(w, h)
    return f"{w // g}:{h // g}"


def _rgb_to_hex(rgb: tuple[int, int, int] | list[int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(
        int(max(0, min(255, rgb[0]))),
        int(max(0, min(255, rgb[1]))),
        int(max(0, min(255, rgb[2]))),
    )


def _kmeans_palette(bgr: np.ndarray, k: int = 5) -> list[ColorSwatch]:
    small = cv2.resize(bgr, (96, 96), interpolation=cv2.INTER_AREA)
    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB).reshape(-1, 3).astype(np.float32)
    k_eff = min(k, len(rgb))
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 12, 1.0)
    _, labels, centers = cv2.kmeans(
        rgb, k_eff, None, criteria, 3, cv2.KMEANS_PP_CENTERS
    )
    counts = Counter(labels.flatten().tolist())
    total = float(len(labels))
    swatches: list[ColorSwatch] = []
    for idx, cnt in counts.most_common():
        c = [int(round(v)) for v in centers[idx].tolist()]
        swatches.append(ColorSwatch(hex=_rgb_to_hex(c), share=round(cnt / total, 3), rgb=c))
    return swatches


def _analyze_look(bgr: np.ndarray) -> ShotLookMetrics:
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
    luma = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
    luma_mean = float(np.mean(luma))
    luma_p95 = float(np.percentile(luma, 95))
    contrast = float(np.std(luma))

    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    saturation = float(np.mean(hsv[:, :, 1]))

    r_mean = float(np.mean(rgb[:, :, 0]))
    b_mean = float(np.mean(rgb[:, :, 2]))
    rb_ratio = (r_mean + 1.0) / (b_mean + 1.0)
    # Approximate correlated color temperature (warmer -> lower K, cooler -> higher K)
    cct = int(max(2600, min(9500, 5600 - (rb_ratio - 1.0) * 2800)))
    if rb_ratio >= 1.12:
        temp_label = "warm"
    elif rb_ratio <= 0.90:
        temp_label = "cool"
    else:
        temp_label = "neutral"

    if luma_mean >= 165 and contrast < 65:
        lighting = "high-key"
    elif luma_mean <= 75 and contrast >= 48:
        lighting = "low-key"
    elif luma_mean <= 80:
        lighting = "moody"
    elif contrast >= 70:
        lighting = "high-contrast"
    elif contrast <= 32:
        lighting = "flat"
    else:
        lighting = "balanced"

    palette = _kmeans_palette(bgr, k=5)
    return ShotLookMetrics(
        luma_mean=round(luma_mean, 1),
        luma_p95=round(luma_p95, 1),
        contrast=round(contrast, 1),
        saturation=round(saturation, 1),
        color_temp_k=cct,
        color_temp_label=temp_label,
        lighting_style=lighting,
        palette=palette,
    )


class _PersonFramingDetector:
    """Fast CPU-only face + person placement, framing scale, and composition detector."""

    def __init__(self) -> None:
        haar_dir = Path(cv2.data.haarcascades)
        self.face_frontal = cv2.CascadeClassifier(str(haar_dir / "haarcascade_frontalface_default.xml"))
        self.face_profile = cv2.CascadeClassifier(str(haar_dir / "haarcascade_profileface.xml"))
        self.hog = cv2.HOGDescriptor()
        self.hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())

    def analyze(self, bgr: np.ndarray) -> FramingMetrics:
        h, w = bgr.shape[:2]
        scale = min(1.0, 480.0 / max(w, h))
        sw, sh = max(64, int(w * scale)), max(64, int(h * scale))
        small = cv2.resize(bgr, (sw, sh), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        gray_eq = cv2.equalizeHist(gray)

        # Symmetry score (left vs flipped-right normalized correlation)
        half = sw // 2
        left = gray[:, :half].astype(np.float32)
        right = cv2.flip(gray[:, sw - half :], 1).astype(np.float32)
        diff = float(np.mean(np.abs(left - right))) / 255.0
        symmetry = round(max(0.0, 1.0 - diff * 2.0), 3)

        # Edge density in top/bottom 25% -> negative space & caption safe zone
        edges = cv2.Canny(gray, 80, 160)
        top_edge = float(np.mean(edges[: max(1, sh // 4), :] > 0))
        bot_edge = float(np.mean(edges[sh - max(1, sh // 4) :, :] > 0))
        neg_top = round(max(0.0, min(100.0, (1.0 - top_edge * 5.0) * 100.0)), 1)
        neg_bot = round(max(0.0, min(100.0, (1.0 - bot_edge * 5.0) * 100.0)), 1)
        caption_zone = "top-third" if neg_top > neg_bot + 10 else "bottom-third"

        boxes: list[PersonBox] = []
        faces = self.face_frontal.detectMultiScale(
            gray_eq, scaleFactor=1.12, minNeighbors=5, minSize=(24, 24)
        )
        if len(faces) == 0:
            faces = self.face_profile.detectMultiScale(
                gray_eq, scaleFactor=1.12, minNeighbors=5, minSize=(24, 24)
            )
        for x, y, bw, bh in faces:
            nx, ny, nw, nh = x / sw, y / sh, bw / sw, bh / sh
            cx, cy = nx + nw / 2, ny + nh / 2
            zone = "left-third" if cx < 0.38 else ("right-third" if cx > 0.62 else "center")
            boxes.append(
                PersonBox(
                    bbox=[round(nx, 3), round(ny, 3), round(nw, 3), round(nh, 3)],
                    kind="face",
                    center_x=round(cx, 3),
                    center_y=round(cy, 3),
                    area_ratio=round(nw * nh, 4),
                    zone=zone,
                )
            )

        # Full/upper body detection via HOG if image >= 128px
        if sw >= 128 and sh >= 128:
            try:
                rects, weights = self.hog.detectMultiScale(
                    small, winStride=(8, 8), padding=(4, 4), scale=1.08
                )
                for (x, y, bw, bh), wt in zip(rects, weights):
                    if float(wt) < 0.55:
                        continue
                    nx, ny, nw, nh = x / sw, y / sh, bw / sw, bh / sh
                    cx, cy = nx + nw / 2, ny + nh / 2
                    zone = "left-third" if cx < 0.38 else ("right-third" if cx > 0.62 else "center")
                    boxes.append(
                        PersonBox(
                            bbox=[round(nx, 3), round(ny, 3), round(nw, 3), round(nh, 3)],
                            kind="person",
                            center_x=round(cx, 3),
                            center_y=round(cy, 3),
                            area_ratio=round(nw * nh, 4),
                            zone=zone,
                        )
                    )
            except Exception:
                pass

        face_boxes = [b for b in boxes if b.kind == "face"]
        person_boxes = [b for b in boxes if b.kind == "person"]
        person_count = max(len(face_boxes), len(person_boxes))

        # Determine shot scale & rule-of-thirds alignment from primary subject
        primary = (
            max(face_boxes, key=lambda b: b.area_ratio)
            if face_boxes
            else (max(person_boxes, key=lambda b: b.area_ratio) if person_boxes else None)
        )
        if primary:
            # Distance to nearest rule-of-thirds intersection (1/3, 2/3)
            power_pts = [(1 / 3, 1 / 3), (2 / 3, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 2 / 3)]
            min_dist = min(
                math.hypot(primary.center_x - px, primary.center_y - py) for px, py in power_pts
            )
            rot_score = round(max(0.0, 1.0 - min_dist * 2.2), 3)
            headroom_pct = round(primary.bbox[1] * 100.0, 1)
            if primary.kind == "face":
                fh = primary.bbox[3]
                if fh >= 0.45:
                    shot_scale = "ECU (Extreme Close-Up)"
                elif fh >= 0.28:
                    shot_scale = "CU (Close-Up)"
                elif fh >= 0.16:
                    shot_scale = "MCU (Medium Close-Up)"
                elif fh >= 0.09:
                    shot_scale = "MS (Medium Shot)"
                else:
                    shot_scale = "WS (Wide Shot)"
                subject_area_pct = round(min(95.0, primary.area_ratio * 420.0), 1)
            else:
                ph = primary.bbox[3]
                shot_scale = "MS (Medium Shot)" if ph >= 0.55 else "WS (Wide Shot)"
                subject_area_pct = round(primary.area_ratio * 100.0, 1)
            primary_zone = primary.zone
        else:
            shot_scale = "B-roll / Screen / Graphic"
            rot_score = 0.0
            headroom_pct = None
            subject_area_pct = 0.0
            primary_zone = "none"

        return FramingMetrics(
            person_count=person_count,
            face_count=len(face_boxes),
            shot_scale=shot_scale,
            primary_zone=primary_zone,
            rule_of_thirds_score=rot_score,
            headroom_pct=headroom_pct,
            subject_area_pct=subject_area_pct,
            negative_space_top_pct=neg_top,
            negative_space_bottom_pct=neg_bot,
            caption_safe_zone=caption_zone,
            symmetry_score=symmetry,
            boxes=boxes[:6],
        )


def _analyze_camera_motion(frame_a: np.ndarray, frame_b: np.ndarray) -> CameraMotionMetrics:
    ga = cv2.cvtColor(cv2.resize(frame_a, (240, 135)), cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(cv2.resize(frame_b, (240, 135)), cv2.COLOR_BGR2GRAY)
    flow = cv2.calcOpticalFlowFarneback(ga, gb, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    fx, fy = flow[:, :, 0], flow[:, :, 1]
    pan_x = float(np.median(fx))
    pan_y = float(np.median(fy))
    mag = np.sqrt(fx * fx + fy * fy)
    energy = float(np.mean(mag))
    shake = float(np.std(mag))

    # Radial divergence estimate for zoom-in / zoom-out
    h, w = ga.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rx = xx - w / 2.0
    ry = yy - h / 2.0
    r_norm = np.sqrt(rx * rx + ry * ry) + 1e-5
    radial = (fx * rx + fy * ry) / r_norm
    zoom_rate = float(np.median(radial))

    if energy < 0.35:
        move = "static"
    elif energy > 8.5:
        move = "whip"
    elif abs(zoom_rate) > 0.7 and abs(zoom_rate) > max(abs(pan_x), abs(pan_y)) * 0.8:
        move = "zoom-in" if zoom_rate > 0 else "zoom-out"
    elif abs(pan_x) > 0.8 and abs(pan_x) > abs(pan_y) * 1.4:
        move = "pan-right" if pan_x < 0 else "pan-left"
    elif abs(pan_y) > 0.8 and abs(pan_y) > abs(pan_x) * 1.4:
        move = "tilt-down" if pan_y < 0 else "tilt-up"
    elif shake > 1.6:
        move = "handheld"
    else:
        move = "subtle-motion"

    return CameraMotionMetrics(
        move=move,
        pan_x=round(pan_x, 3),
        pan_y=round(pan_y, 3),
        zoom_rate=round(zoom_rate, 3),
        motion_energy=round(energy, 3),
        shake_score=round(shake, 3),
    )


def _make_contact_sheet(
    images: list[tuple[Path, str]],
    out_path: Path,
    cols: int = 4,
    thumb_w: int = 320,
) -> Path | None:
    if not images:
        return None
    loaded: list[tuple[Image.Image, str]] = []
    for p, label in images:
        if p.exists():
            im = Image.open(p).convert("RGB")
            ratio = thumb_w / max(1, im.width)
            th = max(60, int(im.height * ratio))
            im = im.resize((thumb_w, th), Image.Resampling.LANCZOS)
            loaded.append((im, label))
    if not loaded:
        return None

    cell_h = max(im.height for im, _ in loaded) + 26
    rows = math.ceil(len(loaded) / cols)
    canvas = Image.new("RGB", (cols * thumb_w, rows * cell_h), (16, 18, 24))
    draw = ImageDraw.Draw(canvas)

    for idx, (im, label) in enumerate(loaded):
        r, c = divmod(idx, cols)
        x0, y0 = c * thumb_w, r * cell_h
        canvas.paste(im, (x0, y0))
        draw.rectangle([x0, y0 + im.height, x0 + thumb_w, y0 + cell_h], fill=(24, 27, 36))
        draw.text((x0 + 6, y0 + im.height + 6), label[:44], fill=(235, 240, 250))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=84)
    return out_path


class VideoDissector:
    """Two-stage local CV (`editast` + OpenCV + FFmpeg) + targeted VLM + `videomd: 1` dissector."""

    def __init__(
        self,
        settings: Settings | None = None,
        store: WorkspaceStore | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.store = store or WorkspaceStore(self.settings.resolve_workspace())
        self.llm = LLMClient(self.settings)
        self._framing = _PersonFramingDetector()
        self.sandbox = SandboxRunner(self.settings)

    def _detect_platform(self, source: str) -> str:
        low = source.lower()
        if "youtube.com" in low or "youtu.be" in low:
            return "youtube"
        if "reddit.com" in low or "redd.it" in low:
            return "reddit"
        if "x.com" in low or "twitter.com" in low:
            return "x"
        if "tiktok.com" in low:
            return "tiktok"
        if "instagram.com" in low:
            return "instagram"
        return "local"

    def _download_video(self, url: str, target_dir: Path) -> tuple[Path, str, str]:
        """Download video via yt-dlp capped at 720p for fast CPU CV processing."""
        out_tmpl = str(target_dir / "source.%(ext)s")
        ffmpeg_bin = self.settings.find_ffmpeg()
        ydl_opts: dict[str, Any] = {
            "format": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]/best",
            "outtmpl": out_tmpl,
            "merge_output_format": "mp4",
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "ffmpeg_location": str(Path(ffmpeg_bin).parent),
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = str(info.get("title") or "Untitled Video")
            vid_id = str(info.get("id") or "")
            downloaded = Path(ydl.prepare_filename(info))
            if not downloaded.exists():
                mp4_cand = target_dir / "source.mp4"
                if mp4_cand.exists():
                    downloaded = mp4_cand
                else:
                    cands = list(target_dir.glob("source.*"))
                    if not cands:
                        raise FileNotFoundError(f"yt-dlp did not produce a video file for {url}")
                    downloaded = cands[0]
        return downloaded, title, vid_id

    def _fetch_transcript(self, source_url: str | None, video_id: str | None) -> tuple[str, list[dict[str, Any]]]:
        """Fetch timestamped transcript for YouTube via youtube-transcript-api (keyless)."""
        if not video_id and source_url:
            m = re.search(r"(?:v=|youtu\.be/|/shorts/)([A-Za-z0-9_-]{11})", source_url)
            if m:
                video_id = m.group(1)
        if not video_id:
            return "", []
        try:
            from youtube_transcript_api import YouTubeTranscriptApi

            api = YouTubeTranscriptApi()
            fetched = api.fetch(video_id, languages=["en", "ko", "ja"])
            segments: list[dict[str, Any]] = []
            for item in fetched:
                text = getattr(item, "text", None) or (item.get("text") if isinstance(item, dict) else "")
                start = float(getattr(item, "start", 0.0) if not isinstance(item, dict) else item.get("start", 0.0))
                dur = float(getattr(item, "duration", 0.0) if not isinstance(item, dict) else item.get("duration", 0.0))
                segments.append({"start": round(start, 2), "end": round(start + dur, 2), "text": str(text).strip()})
            full_text = " ".join(s["text"] for s in segments)
            return full_text, segments
        except Exception:
            return "", []

    def _run_editast(self, video_path: Path, data_dir: Path, slug: str) -> tuple[Any | None, str | None, str | None]:
        """Run open-source `editast` offline CPU Edit AST analyzer."""
        try:
            from editast.context import AnalysisConfig
            from editast.pipeline import analyze as editast_analyze

            cfg = AnalysisConfig(enabled={"text": False, "audio": True, "shots": True, "motion": True, "look": True})
            res = editast_analyze(str(video_path), config=cfg)
            edit = res.edit
            edit_json = data_dir / f"{slug}.edit.json"
            edit.save(str(edit_json))
            fcpxml_rel = None
            try:
                from editast.export.fcpxml import to_fcpxml

                fcpxml_path = data_dir / f"{slug}.fcpxml"
                fcpxml_path.write_text(to_fcpxml(edit), encoding="utf-8")
                fcpxml_rel = f"data/{slug}.fcpxml"
            except Exception:
                pass
            return edit, f"data/{slug}.edit.json", fcpxml_rel
        except Exception:
            return None, None, None

    def _detect_shots_scenedetect(self, video_path: Path, duration_s: float) -> list[tuple[float, float]]:
        try:
            from scenedetect import ContentDetector, detect

            scene_list = detect(str(video_path), ContentDetector(threshold=24.0))
            if scene_list:
                return [(s[0].get_seconds(), s[1].get_seconds()) for s in scene_list]
        except Exception:
            pass
        # Uniform fallback if single continuous shot
        step = min(4.0, max(1.5, duration_s / 6.0))
        out: list[tuple[float, float]] = []
        t = 0.0
        while t < duration_s:
            nxt = min(duration_s, t + step)
            if nxt - t >= 0.3:
                out.append((round(t, 2), round(nxt, 2)))
            t = nxt
        return out or [(0.0, duration_s)]

    def _run_optional_rea_video(self, video_path: Path, package_dir: Path) -> bool:
        """If `rea-video` is installed on host, run its fast shot forensics into `rea/`."""
        rea_bin = self.settings.find_rea_video()
        if not rea_bin:
            return False
        try:
            rea_out = package_dir / "rea_raw"
            rea_out.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [rea_bin, "inspect", str(video_path), "-o", str(rea_out)],
                env=self.settings.env_with_local_bin(),
                timeout=120,
                check=False,
                capture_output=True,
            )
            return any(rea_out.iterdir())
        except Exception:
            return False

    def _measure_video_sync(
        self,
        video_path: Path,
        package_dir: Path,
        slug: str,
        title: str,
        source_url: str | None,
        platform: str,
        transcript: str,
        transcript_segments: list[dict[str, Any]],
        max_shots: int = 36,
    ) -> tuple[VideoDissection, dict[str, Any], Path | None, Path | None]:
        frames_dir = package_dir / "frames"
        data_dir = package_dir / "data"
        frames_dir.mkdir(parents=True, exist_ok=True)
        data_dir.mkdir(parents=True, exist_ok=True)

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise RuntimeError(f"Could not open video file: {video_path}")
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1280)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)
        duration_s = round(n_frames / max(1.0, fps), 2) if n_frames > 0 else 10.0

        # Run editast (open-source Edit AST)
        edit_ast, editast_rel, fcpxml_rel = self._run_editast(video_path, data_dir, slug)

        # Resolve shot spans from editast first, else scenedetect
        raw_shots: list[dict[str, Any]] = []
        if edit_ast is not None:
            try:
                ast_shots = edit_ast.shots()
                for s in ast_shots:
                    if float(s.end) - float(s.start) >= 0.15:
                        raw_shots.append(
                            {
                                "start": round(float(s.start), 2),
                                "end": round(float(s.end), 2),
                                "on_beat": bool(getattr(s, "on_beat", False)),
                                "transition": "cut",
                            }
                        )
            except Exception:
                raw_shots = []

        if len(raw_shots) <= 1 and duration_s > 4.0:
            sd_spans = self._detect_shots_scenedetect(video_path, duration_s)
            if len(sd_spans) > len(raw_shots):
                raw_shots = [
                    {"start": round(a, 2), "end": round(b, 2), "on_beat": False, "transition": "cut"}
                    for a, b in sd_spans
                ]

        if not raw_shots:
            raw_shots = [{"start": 0.0, "end": duration_s, "on_beat": False, "transition": "cut"}]

        # Cap shots for very long videos while preserving full 0-15s hook + representative body
        if len(raw_shots) > max_shots:
            head = [s for s in raw_shots if s["start"] <= 15.0][: max_shots // 2]
            rem = [s for s in raw_shots if s not in head]
            step = max(1, len(rem) // max(1, max_shots - len(head)))
            sampled = rem[::step][: max_shots - len(head)]
            raw_shots = sorted(head + sampled, key=lambda x: x["start"])

        # Extract brightness curve at 0.25s steps (dissect-compatible)
        b_mean: list[float] = []
        b_p95: list[float] = []
        step_s = 0.25 if duration_s <= 90 else 1.0
        t_cur = 0.0
        while t_cur <= duration_s:
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(max(0, int(t_cur * fps)), max(0, n_frames - 1)))
            ok, fr = cap.read()
            if ok and fr is not None:
                sm = cv2.resize(fr, (160, 90))
                rgb = cv2.cvtColor(sm, cv2.COLOR_BGR2RGB).astype(np.float32)
                luma = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
                b_mean.append(round(float(np.mean(luma)), 1))
                b_p95.append(round(float(np.percentile(luma, 95)), 1))
            t_cur += step_s

        # Extract 0-3s dense hook frames (6 frames at 0.0, 0.5, 1.0, 1.5, 2.0, 2.5s)
        hook_frames: list[tuple[Path, str]] = []
        for idx, ht in enumerate([0.0, 0.5, 1.0, 1.5, 2.0, 2.5]):
            if ht > duration_s:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(max(0, int(ht * fps)), max(0, n_frames - 1)))
            ok, fr = cap.read()
            if ok and fr is not None:
                hp = frames_dir / f"hook_{idx:02d}.jpg"
                cv2.imwrite(str(hp), fr, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
                hook_frames.append((hp, f"HOOK t={ht:.1f}s"))
        hook_sheet = _make_contact_sheet(hook_frames, frames_dir / "hook_sheet.jpg", cols=3, thumb_w=340)

        # Per-shot CV analysis: framing, person placement, look/palette, optical-flow camera motion
        shots: list[ShotAnalysis] = []
        timeline_thumbs: list[tuple[Path, str]] = []
        all_swatches: list[ColorSwatch] = []

        for idx, rs in enumerate(raw_shots, start=1):
            st, en = float(rs["start"]), float(rs["end"])
            dur = round(max(0.05, en - st), 2)
            sf = int(st * fps)
            ef = min(max(0, n_frames - 1), int(en * fps))
            mid_f = max(0, min(max(0, n_frames - 1), int(((st + en) / 2.0) * fps)))
            q1_f = max(0, min(max(0, n_frames - 1), int((st + dur * 0.25) * fps)))
            q3_f = max(0, min(max(0, n_frames - 1), int((st + dur * 0.75) * fps)))

            cap.set(cv2.CAP_PROP_POS_FRAMES, mid_f)
            ok_m, fr_mid = cap.read()
            if not ok_m or fr_mid is None:
                continue

            kf_rel = f"frames/shot_{idx:02d}.jpg"
            kf_abs = package_dir / kf_rel
            cv2.imwrite(str(kf_abs), fr_mid, [int(cv2.IMWRITE_JPEG_QUALITY), 84])

            look = _analyze_look(fr_mid)
            framing = self._framing.analyze(fr_mid)
            all_swatches.extend(look.palette[:3])

            cap.set(cv2.CAP_PROP_POS_FRAMES, q1_f)
            ok1, fr1 = cap.read()
            cap.set(cv2.CAP_PROP_POS_FRAMES, q3_f)
            ok3, fr3 = cap.read()
            camera = (
                _analyze_camera_motion(fr1, fr3)
                if (ok1 and ok3 and fr1 is not None and fr3 is not None and q3_f > q1_f)
                else CameraMotionMetrics()
            )

            # Attach overlapping transcript segment
            seg_texts = [
                seg["text"]
                for seg in transcript_segments
                if seg["end"] >= st and seg["start"] <= en
            ]
            seg_str = " ".join(seg_texts).strip()

            shots.append(
                ShotAnalysis(
                    shot_number=idx,
                    start_s=round(st, 2),
                    end_s=round(en, 2),
                    duration_s=dur,
                    start_frame=sf,
                    end_frame=ef,
                    transition_in=str(rs.get("transition", "cut")),
                    on_beat=bool(rs.get("on_beat", False)),
                    keyframe_path=kf_rel,
                    framing=framing,
                    camera=camera,
                    look=look,
                    transcript_segment=seg_str,
                    narrative_role="hook" if st < 3.0 else ("cta" if en >= duration_s - 4.0 else "body"),
                )
            )
            timeline_thumbs.append(
                (
                    kf_abs,
                    f"#{idx:02d} {st:.1f}-{en:.1f}s | {camera.move} | {look.palette[0].hex if look.palette else ''}",
                )
            )

        cap.release()
        timeline_sheet = _make_contact_sheet(
            timeline_thumbs[:24], frames_dir / "timeline_sheet.jpg", cols=4, thumb_w=300
        )

        # Aggregate palette & stats
        durs = [s.duration_s for s in shots] or [duration_s]
        cpm = round((len(shots) / max(1.0, duration_s)) * 60.0, 1)
        avg_sl = round(sum(durs) / len(durs), 2)
        med_sl = round(float(median(durs)), 2)

        # Merge global dominant palette by quantized hex bucket
        pal_weights: dict[str, tuple[float, list[int]]] = {}
        for sw in all_swatches:
            # Bucket RGB to nearest 24 to cluster similar tones
            qrgb = [int((c // 24) * 24 + 12) for c in sw.rgb]
            qhex = _rgb_to_hex(qrgb)
            prev_w, _ = pal_weights.get(qhex, (0.0, qrgb))
            pal_weights[qhex] = (prev_w + sw.share, qrgb)
        tot_w = sum(w for w, _ in pal_weights.values()) or 1.0
        dominant_palette = [
            ColorSwatch(hex=h, share=round(w / tot_w, 3), rgb=rgb)
            for h, (w, rgb) in sorted(pal_weights.items(), key=lambda kv: kv[1][0], reverse=True)[:6]
        ]

        bpm = None
        cut_on_beat_ratio = 0.0
        inferred_rules: list[dict[str, Any]] = []
        has_audio = True
        if edit_ast is not None:
            try:
                has_audio = bool(edit_ast.media.has_audio)
                if edit_ast.music and edit_ast.music.bpm:
                    bpm = round(float(edit_ast.music.bpm), 1)
                if edit_ast.stats:
                    cut_on_beat_ratio = round(float(edit_ast.stats.cut_on_beat_ratio or 0.0), 3)
                for p in edit_ast.patterns or []:
                    inferred_rules.append(
                        {
                            "rule": getattr(p, "rule", ""),
                            "description": getattr(p, "description", ""),
                            "support": getattr(p, "support", None),
                        }
                    )
            except Exception:
                pass

        dom_scale = Counter(s.framing.shot_scale for s in shots).most_common(1)[0][0] if shots else ""
        dom_light = Counter(s.look.lighting_style for s in shots).most_common(1)[0][0] if shots else "balanced"
        dom_temp = Counter(s.look.color_temp_label for s in shots).most_common(1)[0][0] if shots else "neutral"

        hook_shots = [s for s in shots if s.start_s < 3.0]
        first_cut_s = shots[0].end_s if len(shots) > 1 else None
        audio_0_3 = " ".join(s.transcript_segment for s in hook_shots if s.transcript_segment).strip()

        hook_obj = HookBreakdown(
            window_s=3.0,
            hook_cuts=max(0, len(hook_shots) - 1),
            first_cut_s=first_cut_s,
            archetype=(
                "High-Velocity Multi-Cut Hook"
                if len(hook_shots) >= 3
                else (
                    "Face-Forward Authority Hook"
                    if any(s.framing.face_count > 0 for s in hook_shots)
                    else "Visual Demo / Pattern Interrupt"
                )
            ),
            visual_event_0_3s=(
                f"{len(hook_shots)} shot(s) in first 3s; opening {hook_shots[0].framing.shot_scale} "
                f"with {hook_shots[0].camera.move} camera and {hook_shots[0].look.lighting_style} lighting."
                if hook_shots
                else ""
            ),
            audio_line_0_3s=audio_0_3,
            hook_sheet_path="frames/hook_sheet.jpg" if hook_sheet else None,
        )

        rea_used = self._run_optional_rea_video(video_path, package_dir)

        dissection = VideoDissection(
            slug=slug,
            source_url=source_url,
            source_file=str(video_path),
            title=title,
            platform=platform,
            duration_s=duration_s,
            width=width,
            height=height,
            fps=round(fps, 2),
            aspect=_aspect_label(width, height),
            has_audio=has_audio,
            shot_count=len(shots),
            cuts_per_minute=cpm,
            avg_shot_length_s=avg_sl,
            median_shot_length_s=med_sl,
            bpm=bpm,
            cut_on_beat_ratio=cut_on_beat_ratio,
            dominant_palette=dominant_palette,
            brightness_curve={"step_s": step_s, "mean": b_mean, "p95": b_p95},
            dominant_shot_scale=dom_scale,
            dominant_lighting=dom_light,
            dominant_color_temp=dom_temp,
            inferred_edit_rules=inferred_rules,
            hook=hook_obj,
            shots=shots,
            transcript=transcript,
            transcript_segments=transcript_segments,
            package_dir=str(package_dir),
            timeline_sheet_path="frames/timeline_sheet.jpg" if timeline_sheet else None,
            editast_json_path=editast_rel,
            fcpxml_path=fcpxml_rel,
            rea_video_used=rea_used,
        )

        # Build dissect-compatible data/timeline.json payload
        timeline_json = {
            "version": 3,
            "generator": "viral-pakuri",
            "source": source_url or str(video_path),
            "video": {
                "width": width,
                "height": height,
                "fps": round(fps, 2),
                "duration_s": duration_s,
                "aspect": dissection.aspect,
                "frames": n_frames,
            },
            "brightness": dissection.brightness_curve,
            "audio": {"has_audio": has_audio, "bpm": bpm, "cut_on_beat_ratio": cut_on_beat_ratio},
            "shots": [
                {
                    "n": s.shot_number,
                    "start": s.start_s,
                    "end": s.end_s,
                    "dur": s.duration_s,
                    "start_frame": s.start_frame,
                    "end_frame": s.end_frame,
                    "transition_in": {"type": s.transition_in},
                    "camera": s.camera.model_dump(),
                    "framing": s.framing.model_dump(),
                    "look": s.look.model_dump(),
                    "palette": [{"hex": c.hex, "share": c.share} for c in s.look.palette],
                }
                for s in shots
            ],
            "sheets": {
                "hook": hook_obj.hook_sheet_path,
                "timeline": dissection.timeline_sheet_path,
            },
        }
        return dissection, timeline_json, hook_sheet, timeline_sheet

    async def _enrich_with_vlm(
        self,
        dissection: VideoDissection,
        hook_sheet: Path | None,
        timeline_sheet: Path | None,
    ) -> None:
        """Stage 2: Targeted VLM visual & creative semantics over compact contact sheets."""
        if not self.llm.available:
            dissection.one_line_format = (
                f"{dissection.duration_s:.1f}s {dissection.aspect} {dissection.platform} video "
                f"({dissection.cuts_per_minute:.0f} CPM, {dissection.dominant_shot_scale}, {dissection.dominant_lighting} {dissection.dominant_color_temp} grade)."
            )
            dissection.visual_grammar_notes = [
                f"Pacing: {dissection.cuts_per_minute:.1f} cuts/min (avg shot {dissection.avg_shot_length_s:.2f}s).",
                f"Dominant framing: {dissection.dominant_shot_scale}; lighting: {dissection.dominant_lighting} ({dissection.dominant_color_temp}).",
                f"Opening 0-3s uses {dissection.hook.hook_cuts} cut(s) with archetype '{dissection.hook.archetype}'.",
            ]
            dissection.pakuri_constants = [
                f"Preserve opening 0-3s cut tempo (first cut around {dissection.hook.first_cut_s or 1.8}s).",
                f"Mirror {dissection.dominant_shot_scale} subject framing and {dissection.dominant_color_temp} color palette.",
            ]
            dissection.pakuri_variables = [
                "Swap opening pain/curiosity hook line for your product's core promise.",
                "Swap middle proof B-roll with your product's clearest visual transformation.",
            ]
            return

        images = [p for p in (hook_sheet, timeline_sheet) if p and p.exists()]
        shot_summary = [
            {
                "n": s.shot_number,
                "t": f"{s.start_s}-{s.end_s}s",
                "scale": s.framing.shot_scale,
                "zone": s.framing.primary_zone,
                "camera": s.camera.move,
                "light": s.look.lighting_style,
                "temp": s.look.color_temp_label,
                "top_hex": s.look.palette[0].hex if s.look.palette else "",
                "line": s.transcript_segment[:100],
            }
            for s in dissection.shots[:24]
        ]

        system = (
            "You are a cinematographer and viral growth creative director performing a forensic video teardown "
            "for reverse-engineering ('pakuri'). Inspect the attached Hook Sheet (0-3s) and Timeline Contact Sheet "
            "alongside the measured CV telemetry.\n"
            "Return strict JSON with keys:\n"
            "- one_line_format (string)\n"
            "- hook: {archetype, visual_event_0_3s, visual_audio_delta, scroll_stop_mechanism}\n"
            "- narrative_arc: [{stage, time, summary}] (3-6 stages)\n"
            "- visual_grammar_notes: [4-6 concrete observations on composition, person placement, framing, lighting, color palette, editing rhythm]\n"
            "- pakuri_constants: [4-6 exact structural/visual elements to steal]\n"
            "- pakuri_variables: [4-6 slots to replace with the user's product]\n"
            "- shots: [{n, seen_summary, narrative_role (hook|setup|proof|escalation|turn|payoff|cta), visual_hook_device, made_method (live_action|screen_capture|code_render|ai_video|still_motion|anim_2d|cg_3d|avatar), made_confidence (0..1)}]"
        )
        user = (
            f"Title: {dissection.title}\n"
            f"Duration: {dissection.duration_s}s | Aspect: {dissection.aspect} | CPM: {dissection.cuts_per_minute} | BPM: {dissection.bpm}\n"
            f"Dominant Palette: {[c.hex for c in dissection.dominant_palette[:5]]}\n"
            f"Transcript: {dissection.transcript[:1500]}\n"
            f"Measured Shots:\n{json.dumps(shot_summary, ensure_ascii=False)}"
        )

        try:
            data = await self.llm.complete_json(system=system, user=user, images=images, temperature=0.25)
            dissection.one_line_format = str(data.get("one_line_format", dissection.one_line_format))
            hk = data.get("hook") or {}
            if hk.get("archetype"):
                dissection.hook.archetype = str(hk["archetype"])
            if hk.get("visual_event_0_3s"):
                dissection.hook.visual_event_0_3s = str(hk["visual_event_0_3s"])
            if hk.get("visual_audio_delta"):
                dissection.hook.visual_audio_delta = str(hk["visual_audio_delta"])
            if hk.get("scroll_stop_mechanism"):
                dissection.hook.scroll_stop_mechanism = str(hk["scroll_stop_mechanism"])

            dissection.narrative_arc = [
                {
                    "stage": str(a.get("stage", "")),
                    "time": str(a.get("time", "")),
                    "summary": str(a.get("summary", "")),
                }
                for a in (data.get("narrative_arc") or [])
                if isinstance(a, dict)
            ]
            dissection.visual_grammar_notes = [str(x) for x in (data.get("visual_grammar_notes") or [])][:8]
            dissection.pakuri_constants = [str(x) for x in (data.get("pakuri_constants") or [])][:8]
            dissection.pakuri_variables = [str(x) for x in (data.get("pakuri_variables") or [])][:8]

            shot_by_n = {s.shot_number: s for s in dissection.shots}
            for row in data.get("shots") or []:
                if not isinstance(row, dict):
                    continue
                n = row.get("n")
                if n in shot_by_n:
                    s = shot_by_n[n]
                    if row.get("seen_summary"):
                        s.seen_summary = str(row["seen_summary"])[:220]
                    if row.get("narrative_role"):
                        s.narrative_role = str(row["narrative_role"])
                    if row.get("visual_hook_device"):
                        s.visual_hook_device = str(row["visual_hook_device"])
                    if row.get("made_method"):
                        s.made_method = str(row["made_method"])
                    if row.get("made_confidence") is not None:
                        s.made_confidence = float(row["made_confidence"])
        except Exception:
            pass

    async def dissect(
        self,
        source: str,
        title_override: str | None = None,
        skip_vlm: bool = False,
        sandbox_mode: str | None = None,
    ) -> VideoDissection:
        """Dissect a local video file or remote URL (YouTube, X, Reddit, TikTok, Reels) into VIDEO.md + JSON.

        Stage 1 (download + CV/editast) runs inside an isolated Docker sandbox container when available
        (controlled by `PAKURI_SANDBOX=auto|docker|local`), keeping untrusted URLs/media isolated from host keys.
        """
        is_url = source.startswith("http://") or source.startswith("https://")
        platform = self._detect_platform(source)

        temp_slug = slugify(title_override or Path(source).stem or source.split("/")[-1], max_len=40)
        package_dir = self.store.dissection_dir(temp_slug)
        resolved_mode = self.sandbox.resolve_mode(sandbox_mode)

        if resolved_mode == "docker":
            handoff = await asyncio.to_thread(
                self.sandbox.run_stage1_in_docker,
                source,
                package_dir,
                temp_slug,
                title_override,
                platform,
            )
            dissection = VideoDissection.model_validate(handoff["dissection"])
            dissection.package_dir = str(package_dir)
            dissection.sandbox_used = "docker"
            timeline_json = handoff["timeline_json"]
            hook_sheet = (
                package_dir / handoff["hook_sheet_rel"]
                if handoff.get("hook_sheet_rel")
                else None
            )
            timeline_sheet = (
                package_dir / handoff["timeline_sheet_rel"]
                if handoff.get("timeline_sheet_rel")
                else None
            )
        else:
            video_id: str | None = None
            if is_url:
                video_path, dl_title, video_id = await asyncio.to_thread(
                    self._download_video, source, package_dir
                )
                title = title_override or dl_title
                source_url: str | None = source
            else:
                video_path = Path(source).expanduser().resolve()
                if not video_path.exists():
                    raise FileNotFoundError(f"Video file not found: {video_path}")
                title = title_override or video_path.stem
                source_url = None

            transcript, segments = await asyncio.to_thread(
                self._fetch_transcript, source_url, video_id
            )

            dissection, timeline_json, hook_sheet, timeline_sheet = await asyncio.to_thread(
                self._measure_video_sync,
                video_path,
                package_dir,
                temp_slug,
                title,
                source_url,
                platform,
                transcript,
                segments,
            )
            dissection.sandbox_used = "local"

        if not skip_vlm:
            await self._enrich_with_vlm(dissection, hook_sheet, timeline_sheet)

        valid, errors = write_videomd_package(dissection, package_dir, timeline_json)
        dissection.videomd_valid = valid
        dissection.videomd_errors = errors
        self.store.save_dissection(dissection)
        return dissection

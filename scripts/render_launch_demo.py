#!/usr/bin/env python3
"""Programmatic 40-second 1080p 30fps launch demo video renderer for viral-pakuri.

100% deterministic code-rendered motion graphics (Pillow + NumPy + SciPy + FFmpeg libx264).
ZERO AI video generation models used.

Built directly on best-case viral SaaS launch formula:
- 0–3s high-velocity visual pattern-interrupt hook (kinetic 507.2x counter + hard beat cut)
- 128 BPM custom-synthesized electronic groove + riser/impact/keypress SFX
- Real captured Web Studio UI screenshots with smooth eased camera pans/zooms & live HUD animations
- Crisp editorial typography (#0a0b0d graphite, #eef0f4 ink, #e55336 vermilion accent, #34d399 signal green)
"""

from __future__ import annotations

import math
import subprocess
import sys
import wave
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
FPS = 30
DURATION_S = 40.0
TOTAL_FRAMES = int(DURATION_S * FPS)
SR = 48000
BPM = 128.0
BEAT_S = 60.0 / BPM

BG = (10, 11, 13)
SURFACE = (17, 19, 23)
SURFACE2 = (23, 26, 34)
LINE = (42, 47, 58)
INK = (238, 240, 244)
INK2 = (139, 146, 162)
MUTED = (92, 99, 112)
ACCENT = (229, 83, 54)
OK = (52, 211, 153)
WHITE = (255, 255, 255)

FONT_SANS_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_SANS_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
FONT_MONO_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
FONT_MONO_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    key = (path, size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(path, size)
    return _FONT_CACHE[key]


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def ease_out_cubic(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t: float) -> float:
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def ease_in_out_cubic(t: float) -> float:
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def blend_rgb(c1: tuple[int, int, int], c2: tuple[int, int, int], a: float) -> tuple[int, int, int]:
    a = clamp(a)
    return (
        int(c1[0] * (1 - a) + c2[0] * a),
        int(c1[1] * (1 - a) + c2[1] * a),
        int(c1[2] * (1 - a) + c2[2] * a),
    )


def make_grid_bg() -> Image.Image:
    """Precompute a subtle architectural graphite canvas with radial glow and dot grid."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W * 0.5) / (W * 0.55)
    dy = (yy - H * 0.42) / (H * 0.55)
    dist = np.sqrt(dx * dx + dy * dy)
    glow = np.clip(1.0 - dist, 0.0, 1.0) ** 2.4

    arr = np.zeros((H, W, 3), dtype=np.float32)
    arr[:, :, 0] = BG[0] + glow * 26.0
    arr[:, :, 1] = BG[1] + glow * 11.0
    arr[:, :, 2] = BG[2] + glow * 9.0

    # Subtle dot matrix every 48px
    arr[24::48, 24::48, :] += 14.0
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    y: float,
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    cx: float = W / 2,
) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=fnt)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw / 2, y), text, font=fnt, fill=fill)
    return tw, th


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x: int,
    y: int,
    text: str,
    fnt: ImageFont.FreeTypeFont,
    bg: tuple[int, int, int],
    fg: tuple[int, int, int],
    border: tuple[int, int, int] | None = None,
    pad_x: int = 16,
    pad_y: int = 8,
) -> int:
    bbox = draw.textbbox((0, 0), text, font=fnt)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    box = [x, y, x + tw + pad_x * 2, y + th + pad_y * 2]
    draw.rounded_rectangle(box, radius=6, fill=bg, outline=border, width=1 if border else 0)
    draw.text((x + pad_x, y + pad_y - 2), text, font=fnt, fill=fg)
    return box[2]


def composite_ui_window(
    canvas: Image.Image,
    shot: Image.Image,
    zoom: float = 1.0,
    focus_x: float = 0.5,
    focus_y: float = 0.5,
    box_w: int = 1640,
    box_h: int = 860,
    y_offset: int = 152,
    slide_y: float = 0.0,
    alpha: float = 1.0,
) -> tuple[int, int, int, int]:
    """Crop+zoom a real UI screenshot cleanly and place it inside a crisp framed viewport."""
    sw, sh = shot.size
    # Crop region preserving target aspect box_w / box_h
    target_ar = box_w / box_h
    crop_w = sw / zoom
    crop_h = crop_w / target_ar
    if crop_h > sh:
        crop_h = sh / zoom
        crop_w = crop_h * target_ar

    cx = clamp(focus_x, 0.0, 1.0) * sw
    cy = clamp(focus_y, 0.0, 1.0) * sh
    x0 = clamp(cx - crop_w / 2, 0, max(0, sw - crop_w))
    y0 = clamp(cy - crop_h / 2, 0, max(0, sh - crop_h))
    cropped = shot.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize(
        (box_w, box_h), Image.Resampling.LANCZOS
    )

    # Rounded mask + subtle border
    vx = (W - box_w) // 2
    vy = int(y_offset + slide_y)

    # Soft dark drop frame
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle(
        [vx - 3, vy - 3, vx + box_w + 3, vy + box_h + 3],
        radius=16,
        fill=(6, 7, 9),
        outline=(55, 62, 76),
        width=2,
    )

    mask = Image.new("L", (box_w, box_h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, box_w, box_h], radius=13, fill=int(255 * clamp(alpha)))
    canvas.paste(cropped, (vx, vy), mask)
    return vx, vy, box_w, box_h


def draw_header_callout(
    draw: ImageDraw.ImageDraw,
    step_num: str,
    title: str,
    subtitle: str,
    prog: float,
    right_badge: str | None = None,
) -> None:
    e = ease_out_cubic(prog)
    y_shift = int((1.0 - e) * 18)
    # Left step tag + headline
    pill_end = draw_pill(
        draw,
        140,
        46 + y_shift,
        step_num,
        font(FONT_MONO_BOLD, 20),
        bg=(42, 20, 17),
        fg=ACCENT,
        border=ACCENT,
        pad_x=12,
        pad_y=6,
    )
    tx = pill_end + 18
    draw.text((tx, 42 + y_shift), title, font=font(FONT_SANS_BOLD, 38), fill=INK)
    draw.text((tx, 90 + y_shift), subtitle, font=font(FONT_SANS_REG, 22), fill=INK2)
    if right_badge:
        f_b = font(FONT_MONO_BOLD, 18)
        bw = draw.textbbox((0, 0), right_badge, font=f_b)[2] + 28
        draw_pill(
            draw,
            W - 140 - bw,
            54 + y_shift,
            right_badge,
            f_b,
            bg=SURFACE2,
            fg=OK,
            border=(45, 95, 80),
            pad_x=14,
            pad_y=7,
        )


def draw_progress_bar(draw: ImageDraw.ImageDraw, t: float) -> None:
    """Ultra-thin 3px editorial timeline progress bar at bottom."""
    draw.rectangle([0, H - 4, W, H], fill=(22, 25, 32))
    pw = int((t / DURATION_S) * W)
    draw.rectangle([0, H - 4, pw, H], fill=ACCENT)


# ---------- Audio Synthesizer (128 BPM Groove + Risers + Beat Impacts) ----------


def synthesize_audio(wav_path: Path) -> None:
    n_samples = int(DURATION_S * SR)
    t = np.arange(n_samples, dtype=np.float64) / SR
    mix_l = np.zeros(n_samples, dtype=np.float64)
    mix_r = np.zeros(n_samples, dtype=np.float64)

    # 1. Warm sub-pad chord progression (Am9 -> Fmaj7 -> Cmaj9 -> G6, 2 bars each)
    chords = [
        [110.0, 164.81, 196.0, 246.94, 261.63],  # Am9
        [87.31, 130.81, 164.81, 220.0, 261.63],  # Fmaj7
        [130.81, 196.0, 246.94, 293.66, 329.63],  # Cmaj9
        [98.0, 146.83, 196.0, 246.94, 293.66],  # G6
    ]
    bar_s = BEAT_S * 4
    for idx in range(int(DURATION_S / (bar_s * 2)) + 1):
        st = idx * bar_s * 2
        en = min(DURATION_S, st + bar_s * 2)
        i0, i1 = int(st * SR), int(en * SR)
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - st
        env = np.minimum(1.0, seg_t / 0.25) * np.minimum(1.0, (en - st - seg_t) / 0.25)
        chord = chords[idx % len(chords)]
        pad = np.zeros_like(seg_t)
        for fi, freq in enumerate(chord):
            pad += np.sin(2 * np.pi * freq * seg_t + fi * 0.4) * (0.28 if fi == 0 else 0.14)
        mix_l[i0:i1] += pad * env * 0.15
        mix_r[i0:i1] += pad * env * 0.15

    # 2. 128 BPM tight punchy kick + crisp offbeat hi-hat + subtle arp pluck
    arp_notes = [220.0, 261.63, 329.63, 392.0, 440.0, 392.0, 329.63, 293.66]
    rng = np.random.default_rng(42)
    noise_buf = rng.standard_normal(int(0.08 * SR))

    n_beats = int(DURATION_S / BEAT_S)
    for b in range(n_beats):
        bt = b * BEAT_S
        # Kick drum (skip soft intro first beat? no, hit hard right at 0.0s for 0-3s hook!)
        if bt < 38.5:
            k_len = int(0.18 * SR)
            i0 = int(bt * SR)
            i1 = min(n_samples, i0 + k_len)
            kt = np.arange(i1 - i0) / SR
            freq_sweep = 48.0 + 115.0 * np.exp(-kt * 28.0)
            phase = 2 * np.pi * np.cumsum(freq_sweep) / SR
            kick = np.sin(phase) * np.exp(-kt * 16.0) * 0.42
            mix_l[i0:i1] += kick
            mix_r[i0:i1] += kick

        # Offbeat closed hi-hat
        ht = bt + BEAT_S * 0.5
        if 1.5 <= ht < 37.5:
            h_len = int(0.055 * SR)
            i0 = int(ht * SR)
            i1 = min(n_samples, i0 + h_len)
            ht_arr = np.arange(i1 - i0) / SR
            # High-pass feel via first-order difference on noise
            raw_n = noise_buf[: i1 - i0]
            hp = np.diff(raw_n, prepend=0.0)
            hat = hp * np.exp(-ht_arr * 65.0) * 0.09
            pan = 0.6 if b % 2 == 0 else 0.4
            mix_l[i0:i1] += hat * pan
            mix_r[i0:i1] += hat * (1.0 - pan)

        # 16th-note subtle synth pluck (starts at 3.0s)
        if 3.0 <= bt < 36.5:
            for sub in (0, 1, 2, 3):
                pt = bt + sub * (BEAT_S / 4.0)
                if pt >= 36.5:
                    break
                p_len = int(0.14 * SR)
                i0 = int(pt * SR)
                i1 = min(n_samples, i0 + p_len)
                pt_arr = np.arange(i1 - i0) / SR
                f0 = arp_notes[(b * 4 + sub) % len(arp_notes)]
                pluck = (
                    np.sin(2 * np.pi * f0 * pt_arr) * 0.7
                    + np.sin(2 * np.pi * f0 * 2 * pt_arr) * 0.25
                ) * np.exp(-pt_arr * 22.0) * 0.09
                pan = 0.35 if sub % 2 == 0 else 0.65
                mix_l[i0:i1] += pluck * pan
                mix_r[i0:i1] += pluck * (1.0 - pan)

    # 3. Synced Scene-Cut Impact Sub-Drops & Whoosh Risers
    scene_cuts = [0.0, 1.5, 3.0, 6.5, 12.0, 14.0, 16.0, 20.5, 23.0, 29.5, 35.0]
    for ct in scene_cuts:
        # Pre-cut riser (0.28s before cut)
        if ct >= 1.5:
            r_dur = 0.28
            i0 = max(0, int((ct - r_dur) * SR))
            i1 = min(n_samples, int(ct * SR))
            rt = np.linspace(0.0, 1.0, i1 - i0)
            whoosh = rng.standard_normal(i1 - i0) * (rt ** 2.6) * 0.14
            # Simple lowpass smooth for airiness
            whoosh = np.convolve(whoosh, np.ones(12) / 12.0, mode="same")
            mix_l[i0:i1] += whoosh
            mix_r[i0:i1] += whoosh

        # Cut impact hit
        imp_len = int(0.32 * SR)
        i0 = int(ct * SR)
        i1 = min(n_samples, i0 + imp_len)
        it = np.arange(i1 - i0) / SR
        sub_hit = np.sin(2 * np.pi * (95.0 * np.exp(-it * 6.0) + 38.0) * it) * np.exp(-it * 10.0) * 0.34
        click = np.sin(2 * np.pi * 1600.0 * it) * np.exp(-it * 120.0) * 0.12
        mix_l[i0:i1] += sub_hit + click
        mix_r[i0:i1] += sub_hit + click

    # 4. Crisp terminal keystroke clicks during Scene 7 (29.7s - 31.8s)
    for k in range(28):
        kt_s = 29.7 + k * 0.072
        i0 = int(kt_s * SR)
        i1 = min(n_samples, i0 + int(0.015 * SR))
        kt = np.arange(i1 - i0) / SR
        key_sfx = np.sin(2 * np.pi * (2200 + (k % 5) * 180) * kt) * np.exp(-kt * 260.0) * 0.11
        mix_l[i0:i1] += key_sfx
        mix_r[i0:i1] += key_sfx

    # Master fade-out last 1.2s + soft limiter
    fade_n = int(1.2 * SR)
    fade = np.linspace(1.0, 0.0, fade_n)
    mix_l[-fade_n:] *= fade
    mix_r[-fade_n:] *= fade

    stereo = np.stack([np.tanh(mix_l * 1.15), np.tanh(mix_r * 1.15)], axis=1)
    pcm = (np.clip(stereo, -0.98, 0.98) * 32767).astype(np.int16)

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


# ---------- 8-Scene Frame Renderer ----------


def build_renderer(assets_dir: Path) -> Callable[[int], Image.Image]:
    base_bg = make_grid_bg()
    shots = {
        "radar": Image.open(assets_dir / "01_research_radar.png").convert("RGB"),
        "wall": Image.open(assets_dir / "02_outlier_wall.png").convert("RGB"),
        "trends": Image.open(assets_dir / "03_trend_radar.png").convert("RGB"),
        "xray": Image.open(assets_dir / "04_dissect_xray.png").convert("RGB"),
        "hook": Image.open(assets_dir / "05_dissect_hook.png").convert("RGB"),
        "sim": Image.open(assets_dir / "06_blueprint_sim.png").convert("RGB"),
    }

    def render_frame(fi: int) -> Image.Image:
        t = fi / FPS
        canvas = base_bg.copy()
        draw = ImageDraw.Draw(canvas)

        # ---- SCENE 1 (0.0 - 3.0s): 0-3s High-Velocity Pattern Interrupt Hook ----
        if t < 1.5:
            p = ease_out_cubic(t / 1.15)
            val = 1.0 + p * 506.2
            draw_pill(
                draw,
                W // 2 - 175,
                250,
                "STATISTICAL OUTLIER DETECTED",
                font(FONT_MONO_BOLD, 18),
                bg=(42, 20, 17),
                fg=ACCENT,
                border=ACCENT,
            )
            num_txt = f"{val:5.1f}×"
            draw_centered_text(draw, 330, num_txt, font(FONT_MONO_BOLD, 196), ACCENT)
            sub_p = ease_out_cubic((t - 0.25) / 0.45)
            sub_col = blend_rgb(BG, INK, sub_p)
            draw_centered_text(
                draw,
                575 + int((1 - sub_p) * 20),
                "HOW TINY ACCOUNTS BEAT GIANTS.",
                font(FONT_SANS_BOLD, 48),
                sub_col,
            )
            draw_centered_text(
                draw,
                650 + int((1 - sub_p) * 20),
                "Real YouTube outlier · 63.9K views on a 126-view median channel",
                font(FONT_MONO_REG, 22),
                blend_rgb(BG, INK2, sub_p),
            )

        elif t < 3.0:
            lt = t - 1.5
            # Sharp 3-frame vermilion flash on beat cut
            if lt < 0.09:
                flash = Image.new("RGB", (W, H), blend_rgb(BG, ACCENT, 1.0 - lt / 0.09))
                canvas = flash
                draw = ImageDraw.Draw(canvas)
            p1 = ease_out_back(min(1.0, lt / 0.38))
            p2 = ease_out_back(min(1.0, max(0.0, lt - 0.32) / 0.42))
            draw_centered_text(
                draw,
                340 + int((1 - p1) * 35),
                "STOP GUESSING VIRAL.",
                font(FONT_SANS_BOLD, 74),
                INK2,
            )
            draw_centered_text(
                draw,
                450 + int((1 - p2) * 40),
                "REVERSE-ENGINEER IT.",
                font(FONT_SANS_BOLD, 104),
                INK if lt < 0.55 else ACCENT,
            )
            draw_centered_text(
                draw,
                610,
                "viral-pakuri  ·  Open-Source AI Creative Director",
                font(FONT_MONO_BOLD, 24),
                INK2,
            )

        # ---- SCENE 2 (3.0 - 6.5s): Split-Screen Contrast (Old Tools vs viral-pakuri) ----
        elif t < 6.5:
            lt = t - 3.0
            p_left = ease_out_cubic(lt / 0.45)
            p_right = ease_out_cubic((lt - 0.35) / 0.5)

            draw_centered_text(draw, 95, "WHY EVERY OTHER VIRAL TOOL STOPS HALFWAY", font(FONT_MONO_BOLD, 24), INK2)

            # Left card (Old tools)
            lx = int(140 - (1 - p_left) * 60)
            draw.rounded_rectangle([lx, 185, lx + 770, 880], radius=14, fill=(14, 15, 19), outline=(38, 42, 52), width=2)
            draw.text((lx + 44, 232), "OTHER TOOLS", font=font(FONT_MONO_BOLD, 22), fill=MUTED)
            draw.text((lx + 44, 276), "Metrics ≠ Blueprint", font=font(FONT_SANS_BOLD, 46), fill=INK2)
            old_items = [
                "✕  Single-platform silos (YouTube-only)",
                "✕  Stops at titles & raw transcripts",
                "✕  Zero framing, person placement, or color grade",
                "✕  Closed $99–$999/mo SaaS dashboards",
                "✕  Untrusted downloads run on your host",
            ]
            for idx, txt in enumerate(old_items):
                draw.text((lx + 44, 380 + idx * 82), txt, font=font(FONT_SANS_REG, 27), fill=MUTED)

            # Right card (viral-pakuri)
            rx = int(1010 + (1 - p_right) * 60)
            draw.rounded_rectangle([rx, 185, rx + 770, 880], radius=14, fill=SURFACE, outline=ACCENT, width=3)
            draw.text((rx + 44, 232), "VIRAL-PAKURI", font=font(FONT_MONO_BOLD, 22), fill=ACCENT)
            draw.text((rx + 44, 276), "End-to-End Pakuri Engine", font=font(FONT_SANS_BOLD, 46), fill=INK)
            new_items = [
                "✓  4-Platform Deep Research (YT · Reddit · X · TikTok)",
                "✓  Dual Statistical Outlier (Mod-Z) + Live Trend Radar",
                "✓  Live X-Ray CV + Neon VLM → Official VIDEO.md",
                "✓  Isolated Docker Sandbox (--read-only · 0 host keys)",
                "✓  Shootable 0–3s Hooks + 9:16 Simulator · CLI & MCP",
            ]
            for idx, txt in enumerate(new_items):
                col = INK if lt > 0.65 + idx * 0.14 else MUTED
                draw.text((rx + 44, 380 + idx * 82), txt, font=font(FONT_SANS_BOLD if col == INK else FONT_SANS_REG, 26), fill=col)

        # ---- SCENE 3 (6.5 - 12.0s): Live Product — Outlier Radar & 507.2x Hover Card ----
        elif t < 12.0:
            lt = t - 6.5
            draw_header_callout(
                draw,
                "STEP 01",
                "Multi-Round Deep Research & Outlier Radar",
                "Finds low-follower breakout hits across YouTube, Reddit, X & TikTok — zero platform API keys needed",
                lt / 0.5,
                right_badge="507.2× OUTLIER CAUGHT",
            )
            z = lerp(1.0, 1.32, ease_in_out_cubic(lt / 5.2))
            fx_pos = lerp(0.50, 0.72, ease_in_out_cubic(lt / 5.2))
            fy_pos = lerp(0.50, 0.56, ease_in_out_cubic(lt / 5.2))
            slide = (1.0 - ease_out_cubic(lt / 0.55)) * 42
            composite_ui_window(canvas, shots["radar"], zoom=z, focus_x=fx_pos, focus_y=fy_pos, slide_y=slide)

        # ---- SCENE 4 (12.0 - 16.0s): Fast 2-Shot Montage — Outlier Wall + Trend Radar ----
        elif t < 14.0:
            lt = t - 12.0
            draw_header_callout(
                draw,
                "STEP 01B",
                "Visual Outlier Wall",
                "Channel-median lift (507× · 277× · 79×) · Shorts vs Long-form separated · Non-replicable spikes filtered",
                lt / 0.35,
                right_badge="MOD-Z ≥ 3.5 DUAL GATE",
            )
            z = lerp(1.02, 1.14, ease_out_cubic(lt / 2.0))
            fy_pos = lerp(0.42, 0.55, ease_in_out_cubic(lt / 2.0))
            composite_ui_window(canvas, shots["wall"], zoom=z, focus_x=0.5, focus_y=fy_pos)

        elif t < 16.0:
            lt = t - 14.0
            draw_header_callout(
                draw,
                "TREND RADAR",
                "Live Viral Momentum Across 4 Global Feeds",
                "YouTube Shorts (7d) · TikTok Trending · Google Trends (US/KR/JP) · Hacker News — with auto promo angles",
                lt / 0.35,
                right_badge="38 LIVE SIGNALS",
            )
            z = lerp(1.02, 1.15, ease_out_cubic(lt / 2.0))
            composite_ui_window(canvas, shots["trends"], zoom=z, focus_x=0.48, focus_y=0.42)

        # ---- SCENE 5 (16.0 - 23.0s): Hero WOW — Live X-Ray Dissector + Docker Sandbox + Hook Sheet ----
        elif t < 20.5:
            lt = t - 16.0
            draw_header_callout(
                draw,
                "STEP 02",
                "Live X-Ray Video Dissector + Color Barcode",
                "Real <video> synced to Rule-of-Thirds, subject boxes, safe zone, cut countdown, editast BPM & VIDEO.md",
                lt / 0.45,
                right_badge="DOCKER SANDBOX · --read-only",
            )
            z = lerp(1.02, 1.28, ease_in_out_cubic(lt / 4.2))
            fx_pos = lerp(0.50, 0.44, ease_in_out_cubic(lt / 4.2))
            fy_pos = lerp(0.52, 0.58, ease_in_out_cubic(lt / 4.2))
            vx, vy, bw, bh = composite_ui_window(canvas, shots["xray"], zoom=z, focus_x=fx_pos, focus_y=fy_pos)
            # Animated glowing playhead indicator bar at bottom of window
            draw = ImageDraw.Draw(canvas)
            scan_x = int(vx + 60 + ((lt / 4.5) % 1.0) * (bw - 120))
            draw.rounded_rectangle([vx + 32, vy + bh - 52, vx + 380, vy + bh - 16], radius=6, fill=(10, 11, 13), outline=ACCENT, width=1)
            draw.text(
                (vx + 46, vy + bh - 44),
                f"X-RAY SYNC · 21 SHOTS · 21.9 CPM · 141 BPM",
                font=font(FONT_MONO_BOLD, 14),
                fill=ACCENT,
            )
            draw.line([(scan_x, vy + bh - 10), (scan_x, vy + bh)], fill=ACCENT, width=4)

        elif t < 23.0:
            lt = t - 20.5
            draw_header_callout(
                draw,
                "0–3s HOOK",
                "Frame-by-Frame Hook Forensics",
                "Dense 0.5s contact sheets sent to Gemini 4 Neon — 90% fewer VLM tokens than naive video ingestion",
                lt / 0.35,
                right_badge="OFFICIAL videomd: 1 PASS",
            )
            z = lerp(1.05, 1.22, ease_in_out_cubic(lt / 2.4))
            composite_ui_window(canvas, shots["hook"], zoom=z, focus_x=0.46, focus_y=0.68)

        # ---- SCENE 6 (23.0 - 29.5s): Hero WOW — Side-by-Side 9:16 Pakuri Simulator ----
        elif t < 29.5:
            lt = t - 23.0
            draw_header_callout(
                draw,
                "STEP 03",
                "Side-by-Side 9:16 Pakuri Hook Simulator",
                "Steal the exact cut rhythm, framing & hex palette — preview 6 shootable hooks & storyboard before filming",
                lt / 0.45,
                right_badge="6 HOOKS + STORYBOARD",
            )
            z = lerp(1.02, 1.36, ease_in_out_cubic(min(1.0, lt / 3.8)))
            fx_pos = lerp(0.50, 0.38, ease_in_out_cubic(min(1.0, lt / 3.8)))
            fy_pos = lerp(0.52, 0.62, ease_in_out_cubic(min(1.0, lt / 3.8)))
            vx, vy, bw, bh = composite_ui_window(canvas, shots["sim"], zoom=z, focus_x=fx_pos, focus_y=fy_pos)
            # Live simulated 0-3s countdown pill in corner
            draw = ImageDraw.Draw(canvas)
            sim_t = (lt * 0.9) % 3.0
            is_cut = 2.65 <= sim_t <= 2.95
            badge_txt = "⚡ CUT @ 2.7s!" if is_cut else f"▶ SIMULATING 0–3s HOOK · {sim_t:0.1f}s / 3.0s"
            draw_pill(
                draw,
                vx + bw - 390,
                vy + bh - 56,
                badge_txt,
                font(FONT_MONO_BOLD, 16),
                bg=ACCENT if is_cut else (14, 16, 22),
                fg=WHITE if is_cut else INK,
                border=ACCENT,
                pad_x=14,
                pad_y=8,
            )

        # ---- SCENE 7 (29.5 - 35.0s): Agent-Native Terminal (CLI + MCP + Claude/Codex Plugin) ----
        elif t < 35.0:
            lt = t - 29.5
            draw_header_callout(
                draw,
                "AGENT-NATIVE",
                "CLI · MCP Server · Claude Code & Codex Plugin",
                "Zero skill boilerplate — any coding or marketing agent reads VIDEO.md layer-by-layer via 8 MCP tools",
                lt / 0.4,
                right_badge="8 MCP TOOLS · MIT",
            )
            # Left Terminal Window
            tx, ty, tw, th = 140, 178, 940, 790
            draw.rounded_rectangle([tx, ty, tx + tw, ty + th], radius=14, fill=(11, 13, 17), outline=(52, 58, 72), width=2)
            draw.rectangle([tx + 2, ty + 2, tx + tw - 2, ty + 44], fill=(20, 23, 30))
            for ci, col in enumerate(((229, 83, 54), (245, 158, 11), (52, 211, 153))):
                draw.ellipse([tx + 20 + ci * 22, ty + 17, tx + 32 + ci * 22, ty + 29], fill=col)
            draw.text((tx + 100, ty + 14), "terminal · viral-pakuri", font=font(FONT_MONO_REG, 16), fill=INK2)

            cmd1 = "$ claude plugin install viral-pakuri"
            cmd2 = "$ uv run viral-pakuri dissect https://yt.be/shorts/FtNWr --sandbox docker"
            n1 = int(clamp(lt / 0.9) * len(cmd1))
            n2 = int(clamp((lt - 1.1) / 1.3) * len(cmd2))
            draw.text((tx + 28, ty + 74), cmd1[:n1], font=font(FONT_MONO_BOLD, 21), fill=OK)
            if lt > 1.0:
                draw.text((tx + 28, ty + 114), "✓ Installed MCP plugin (8 tools registered)", font=font(FONT_MONO_REG, 19), fill=INK2)
            if lt > 1.1:
                draw.text((tx + 28, ty + 170), cmd2[:n2], font=font(FONT_MONO_BOLD, 19), fill=INK)

            tree_lines = [
                (2.5, "runs/dissections/outlier-short/", ACCENT),
                (2.7, "├── VIDEO.md                # videomd: 1 PASS ✓", OK),
                (2.9, "├── video/timeline.md       # 21 shots · 21.9 CPM", INK),
                (3.1, "├── video/look.md           # hex palette + framing", INK),
                (3.3, "├── video/x-pakuri.md       # constants vs variables", INK),
                (3.5, "├── data/timeline.json      # frame-accurate CV", INK2),
                (3.7, "├── data/outlier.edit.json  # editast AST · 141 BPM", INK2),
                (3.9, "├── data/outlier.fcpxml     # Resolve / Premiere", INK2),
                (4.1, "└── frames/hook_sheet.jpg   # 0–3s 6-frame sheet", INK2),
            ]
            for idx, (appear_t, line, col) in enumerate(tree_lines):
                if lt >= appear_t:
                    draw.text((tx + 28, ty + 236 + idx * 54), line, font=font(FONT_MONO_REG, 20), fill=col)

            # Right MCP Tools Grid
            mx, my, mw, mh = 1110, 178, 670, 790
            draw.rounded_rectangle([mx, my, mx + mw, my + mh], radius=14, fill=SURFACE, outline=LINE, width=2)
            draw.text((mx + 30, my + 28), "EXPOSED MCP TOOLS (stdio / HTTP)", font=font(FONT_MONO_BOLD, 18), fill=ACCENT)
            tools = [
                ("deep_research", "4-platform multi-round outlier sweep"),
                ("trend_radar", "Live Shorts · TikTok · Google Trends · HN"),
                ("dissect_video", "Docker sandbox CV + Neon VLM → VIDEO.md"),
                ("batch_dissect", "Direct multi-URL sandboxed ingestion"),
                ("read_videomd_layer", "Token-efficient progressive VIDEO.md reader"),
                ("generate_hooks", "6 shootable 0–3s hooks with framing & hex"),
                ("build_pakuri_blueprint", "formula.md + promo-blueprint.md storyboard"),
                ("list_workspace_artifacts", "Inspect saved runs, dissections & blueprints"),
            ]
            for idx, (tname, tdesc) in enumerate(tools):
                ry = my + 78 + idx * 86
                active = lt >= 0.4 + idx * 0.25
                draw.rounded_rectangle(
                    [mx + 24, ry, mx + mw - 24, ry + 72],
                    radius=8,
                    fill=SURFACE2 if active else (13, 15, 19),
                    outline=ACCENT if (active and idx in (0, 2, 6)) else LINE,
                    width=1,
                )
                draw.text((mx + 40, ry + 12), tname, font=font(FONT_MONO_BOLD, 19), fill=INK if active else MUTED)
                draw.text((mx + 40, ry + 41), tdesc, font=font(FONT_SANS_REG, 16), fill=INK2 if active else MUTED)

        # ---- SCENE 8 (35.0 - 40.0s): Clean Editorial Brand Reveal & CTA ----
        else:
            lt = t - 35.0
            p = ease_out_back(min(1.0, lt / 0.7))
            p2 = ease_out_cubic(min(1.0, max(0.0, lt - 0.45) / 0.6))

            # Brand mark
            bx, by = W // 2 - 42, 230 + int((1 - p) * 28)
            draw.rounded_rectangle([bx, by, bx + 84, by + 84], radius=16, fill=ACCENT)
            draw_centered_text(draw, by + 22, "VP", font(FONT_SANS_BOLD, 38), WHITE, cx=W / 2)

            draw_centered_text(
                draw,
                345 + int((1 - p) * 24),
                "viral-pakuri",
                font(FONT_SANS_BOLD, 118),
                INK,
            )
            draw_centered_text(
                draw,
                492,
                "Deep Research  ·  Outlier Radar  ·  X-Ray Dissection  ·  Promo Blueprints",
                font(FONT_SANS_REG, 30),
                blend_rgb(BG, INK2, p2),
            )

            # Tech stack chips row
            chips = ["OPEN SOURCE · MIT", "CLI + MCP + WEB STUDIO", "DOCKER SANDBOX", "VIDEO.md + EDITAST"]
            f_ch = font(FONT_MONO_BOLD, 18)
            total_cw = sum(draw.textbbox((0, 0), c, font=f_ch)[2] + 36 for c in chips) + 16 * (len(chips) - 1)
            cx_cur = (W - total_cw) // 2
            for c in chips:
                cx_cur = draw_pill(
                    draw, cx_cur, 575, c, f_ch, bg=SURFACE2, fg=INK, border=LINE, pad_x=18, pad_y=10
                ) + 16

            # GitHub CTA box with blinking cursor
            cursor = "_" if int(lt * 3) % 2 == 0 else " "
            cta_txt = f"github.com/minsing-jin/viral-pakuri{cursor}"
            f_cta = font(FONT_MONO_BOLD, 30)
            cw = draw.textbbox((0, 0), cta_txt, font=f_cta)[2] + 64
            draw.rounded_rectangle(
                [(W - cw) // 2, 695, (W + cw) // 2, 775],
                radius=10,
                fill=(38, 17, 14),
                outline=ACCENT,
                width=2,
            )
            draw_centered_text(draw, 718, cta_txt, f_cta, WHITE)

            draw_centered_text(
                draw,
                828,
                "100% Code-Rendered Launch Demo  ·  Built with viral-pakuri's own formula",
                font(FONT_MONO_REG, 18),
                MUTED,
            )

        draw_progress_bar(draw, t)
        return canvas

    return render_frame


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    assets_dir = root / "demo_assets"
    out_dir = root / "demo"
    out_dir.mkdir(parents=True, exist_ok=True)
    wav_path = out_dir / "soundtrack.wav"
    out_mp4 = out_dir / "viral-pakuri-launch-40s.mp4"

    print("1/3 Synthesizing 128 BPM electronic soundtrack + synced cut SFX...")
    synthesize_audio(wav_path)

    print(f"2/3 Rendering {TOTAL_FRAMES} frames ({W}x{H} @ {FPS}fps = {DURATION_S:.1f}s) directly to FFmpeg...")
    ffmpeg_bin = str(Path.home() / ".local" / "bin" / "ffmpeg")
    if not Path(ffmpeg_bin).exists():
        ffmpeg_bin = "ffmpeg"

    cmd = [
        ffmpeg_bin,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-i", str(wav_path),
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "19",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    renderer = build_renderer(assets_dir)
    for fi in range(TOTAL_FRAMES):
        img = renderer(fi)
        proc.stdin.write(img.tobytes())
        if (fi + 1) % 150 == 0:
            print(f"   rendered {fi + 1}/{TOTAL_FRAMES} frames ({(fi + 1) / FPS:.1f}s)")

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
    ret = proc.wait()
    if ret != 0:
        print("FFmpeg error:", err[-1200:], file=sys.stderr)
        return ret

    try:
        wav_path.unlink()
    except Exception:
        pass

    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"3/3 Done! {out_mp4} ({size_mb:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

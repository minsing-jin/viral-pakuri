"""Official `videomd: 1` package writer and validator (compatible with `rea-video` / `ReaVideoLab/videomd`)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import videomd
import yaml

from viral_pakuri import __version__
from viral_pakuri.models import VideoDissection

VALID_MADE_IDS = {
    "live_action",
    "ai_video",
    "avatar",
    "cg_3d",
    "code_render",
    "screen_capture",
    "still_motion",
    "static_hold",
    "anim_2d",
    "stop_motion",
    "film_footage",
}


def _estimate_tokens(text: str) -> int:
    ascii_chars = sum(1 for c in text if ord(c) < 128)
    non_ascii = len(text) - ascii_chars
    return max(1, int(ascii_chars / 4 + non_ascii * 0.75))


def _valid_name(slug: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", slug.lower()).strip("-")
    cleaned = cleaned[:60].strip("-")
    return cleaned or "video-clip"


def _sanitize_made(value: str) -> str:
    v = (value or "live_action").strip().lower().replace(" ", "_")
    if v in VALID_MADE_IDS or v.startswith("x-"):
        return v
    return "live_action"


def _clean_pipe(text: str) -> str:
    return re.sub(r"[\r\n|]+", " ", (text or "")).strip()


def _front_matter(meta: dict[str, Any], body: str) -> str:
    dumped = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True).strip()
    return f"---\n{dumped}\n---\n\n{body.strip()}\n"


def write_videomd_package(
    dissection: VideoDissection,
    package_dir: Path,
    timeline_json: dict[str, Any],
) -> tuple[bool, list[str]]:
    """Emit a full spec-compliant `videomd: 1` package and validate it with `videomd.check()`."""
    video_dir = package_dir / "video"
    shots_dir = video_dir / "shots"
    data_dir = package_dir / "data"
    for d in (video_dir, shots_dir, data_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Save dissect-style data/timeline.json
    timeline_json_path = data_dir / "timeline.json"
    timeline_json_path.write_text(json.dumps(timeline_json, indent=2), encoding="utf-8")

    # Compute made_mix duration shares
    total_dur = max(0.01, sum(s.duration_s for s in dissection.shots) or dissection.duration_s)
    mix_acc: dict[str, float] = {}
    for s in dissection.shots:
        m = _sanitize_made(s.made_method)
        mix_acc[m] = mix_acc.get(m, 0.0) + s.duration_s
    made_mix = (
        {k: round(v / total_dur, 3) for k, v in mix_acc.items()}
        if mix_acc
        else {"live_action": 1.0}
    )

    # L2: video/timeline.md
    tl_rows: list[str] = []
    for s in dissection.shots:
        seen = _clean_pipe(
            s.seen_summary
            or f"{s.framing.shot_scale} ({s.framing.primary_zone}), {s.look.lighting_style} {s.look.color_temp_label}"
        )[:160]
        cam = _clean_pipe(f"{s.camera.move} ({s.framing.shot_scale})")
        made_id = _sanitize_made(s.made_method)
        pct = int(round(max(0.1, min(1.0, s.made_confidence)) * 100))
        row = f"#{s.shot_number:02d} {s.start_s:.2f}-{s.end_s:.2f} | seen {seen} | camera {cam}"
        if s.transition_in and s.transition_in != "cut":
            row += f" | transition {_clean_pipe(s.transition_in)}"
        if s.narrative_role:
            row += f" | story {_clean_pipe(s.narrative_role)}"
        row += f" | made~ {made_id} {pct}%"
        tl_rows.append(row)

    tl_body = (
        "# Timeline\n\n"
        "```videomd-timeline\n"
        + "\n".join(tl_rows)
        + "\n```\n"
    )
    tl_tokens = _estimate_tokens(tl_body)
    (video_dir / "timeline.md").write_text(
        _front_matter({"videomd": 1, "part": "timeline", "shots": len(dissection.shots), "tokens": tl_tokens}, tl_body),
        encoding="utf-8",
    )

    # L2: video/look.md
    pal_lines = [
        f"- `{c.hex}` ({c.share * 100:.1f}%)" for c in dissection.dominant_palette[:6]
    ]
    look_body = "\n".join(
        [
            "# Look: Composition, Person Placement, Lighting & Color Grade",
            "",
            f"- **Dominant Shot Scale**: {dissection.dominant_shot_scale or 'mixed'}",
            f"- **Dominant Lighting**: {dissection.dominant_lighting or 'balanced'}",
            f"- **Dominant Color Temperature**: {dissection.dominant_color_temp}",
            f"- **Aspect & Resolution**: {dissection.aspect} ({dissection.width}x{dissection.height} @ {dissection.fps:.1f}fps)",
            "",
            "## Dominant Color Palette",
            *(pal_lines or ["- No swatches measured"]),
            "",
            "## Visual Grammar Notes",
            *([f"- {n}" for n in dissection.visual_grammar_notes] or ["- Measured per-shot in `video/shots/*.md`."]),
        ]
    )
    look_tokens = _estimate_tokens(look_body)
    (video_dir / "look.md").write_text(
        _front_matter({"videomd": 1, "part": "look", "tokens": look_tokens}, look_body),
        encoding="utf-8",
    )

    # L2: video/sound.md
    sound_body = "\n".join(
        [
            "# Sound, Pacing & Edit Rhythm",
            "",
            f"- **Has Audio**: {dissection.has_audio}",
            f"- **Estimated BPM**: {dissection.bpm if dissection.bpm else 'n/a'}",
            f"- **Cuts Per Minute (CPM)**: {dissection.cuts_per_minute:.1f}",
            f"- **Average Shot Length (ASL)**: {dissection.avg_shot_length_s:.2f}s (median {dissection.median_shot_length_s:.2f}s)",
            f"- **Cut-on-Beat Ratio**: {dissection.cut_on_beat_ratio * 100:.0f}%",
            "",
            "## Inferred Edit Rules (`editast`)",
            *(
                [f"- `{r.get('rule')}`: {r.get('description', '')}" for r in dissection.inferred_edit_rules]
                or ["- Freeform pacing (no strict repeating beat rule detected)."]
            ),
        ]
    )
    sound_tokens = _estimate_tokens(sound_body)
    (video_dir / "sound.md").write_text(
        _front_matter({"videomd": 1, "part": "sound", "tokens": sound_tokens}, sound_body),
        encoding="utf-8",
    )

    # L2: video/content.md
    arc_lines = [
        f"- **{a.get('stage', 'Beat')}** ({a.get('time', '')}): {a.get('summary', '')}"
        for a in dissection.narrative_arc
    ]
    content_body = "\n".join(
        [
            "# Content, Hook Mechanics & Narrative Arc",
            "",
            f"- **One-Line Format**: {dissection.one_line_format or dissection.title}",
            f"- **Hook Archetype (0-3s)**: {dissection.hook.archetype}",
            f"- **0-3s Cuts**: {dissection.hook.hook_cuts} (first cut: {dissection.hook.first_cut_s}s)",
            f"- **Visual Event (0-3s)**: {dissection.hook.visual_event_0_3s or 'See frames/hook_sheet.jpg'}",
            f"- **Audio Line (0-3s)**: {dissection.hook.audio_line_0_3s or 'n/a'}",
            f"- **Visual-Audio Delta**: {dissection.hook.visual_audio_delta or 'n/a'}",
            f"- **Scroll-Stop Mechanism**: {dissection.hook.scroll_stop_mechanism or 'n/a'}",
            "",
            "## Narrative Arc",
            *(arc_lines or ["- See `video/timeline.md` for shot-by-shot progression."]),
            "",
            "## Transcript Excerpt",
            dissection.transcript[:2500] if dissection.transcript else "_No transcript extracted._",
        ]
    )
    content_tokens = _estimate_tokens(content_body)
    (video_dir / "content.md").write_text(
        _front_matter({"videomd": 1, "part": "content", "tokens": content_tokens}, content_body),
        encoding="utf-8",
    )

    # L2: video/x-pakuri.md (producer-defined topic allowed by videomd: 1)
    pakuri_body = "\n".join(
        [
            "# Pakuri Reverse-Engineering Contract",
            "",
            "## Constants (Keep These Structural Mechanics)",
            *([f"- {c}" for c in dissection.pakuri_constants] or ["- Match opening 0-3s cut density and framing scale."]),
            "",
            "## Variables (Swap For Your Product / Promotion)",
            *([f"- {v}" for v in dissection.pakuri_variables] or ["- Replace subject, product UI demo, spoken pain hook, and CTA."]),
        ]
    )
    pakuri_tokens = _estimate_tokens(pakuri_body)
    (video_dir / "x-pakuri.md").write_text(
        _front_matter({"videomd": 1, "part": "x-pakuri", "tokens": pakuri_tokens}, pakuri_body),
        encoding="utf-8",
    )

    # L3: video/shots/01.md .. NN.md
    shot_tokens_list: list[int] = []
    width_digits = max(2, len(str(len(dissection.shots))))
    for s in dissection.shots:
        swatches = ", ".join(f"`{c.hex}` ({c.share * 100:.0f}%)" for c in s.look.palette[:5])
        shot_body = "\n".join(
            [
                f"# Shot {s.shot_number:0{width_digits}d} ({s.start_s:.2f}s - {s.end_s:.2f}s)",
                "",
                f"- **Seen**: {s.seen_summary or 'Measured keyframe'}",
                f"- **Narrative Role**: {s.narrative_role or 'body'}",
                f"- **Visual Hook Device**: {s.visual_hook_device or 'none'}",
                f"- **Person Placement & Framing**: {s.framing.shot_scale} | persons={s.framing.person_count}, faces={s.framing.face_count}, zone=`{s.framing.primary_zone}`, rule_of_thirds={s.framing.rule_of_thirds_score:.2f}, subject_area={s.framing.subject_area_pct:.1f}%, headroom={s.framing.headroom_pct if s.framing.headroom_pct is not None else 'n/a'}%, caption_safe=`{s.framing.caption_safe_zone}`",
                f"- **Camera Motion**: `{s.camera.move}` (pan_x={s.camera.pan_x:.2f}, pan_y={s.camera.pan_y:.2f}, zoom={s.camera.zoom_rate:.3f}, energy={s.camera.motion_energy:.2f})",
                f"- **Lighting & Color**: `{s.look.lighting_style}`, temp={s.look.color_temp_k}K (`{s.look.color_temp_label}`), luma={s.look.luma_mean:.1f}, sat={s.look.saturation:.1f}",
                f"- **Palette**: {swatches or 'n/a'}",
                f"- **Transcript**: {s.transcript_segment or '_none_'}",
            ]
        )
        st = _estimate_tokens(shot_body)
        shot_tokens_list.append(st)

        shot_meta: dict[str, Any] = {
            "videomd": 1,
            "part": "shot",
            "shot": s.shot_number,
            "time": [round(s.start_s, 2), round(s.end_s, 2)],
            "tokens": st,
            "inferred": {
                "made": _sanitize_made(s.made_method),
                "p": round(max(0.05, min(1.0, s.made_confidence)), 2),
            },
        }
        if s.keyframe_path:
            rel_kf = Path(s.keyframe_path)
            if not rel_kf.is_absolute() and (package_dir / rel_kf).exists():
                shot_meta["frames"] = {"first": str(rel_kf)}

        (shots_dir / f"{s.shot_number:0{width_digits}d}.md").write_text(
            _front_matter(shot_meta, shot_body),
            encoding="utf-8",
        )

    avg_shot_tokens = int(sum(shot_tokens_list) / max(1, len(shot_tokens_list)))

    # L0 + L1: VIDEO.md
    map_lines = [
        f"video/timeline.md | {tl_tokens} | Shot-by-shot timeline ({len(dissection.shots)} shots)",
        f"video/content.md | {content_tokens} | Hook 0-3s mechanics, narrative arc, and transcript",
        f"video/look.md | {look_tokens} | Composition, person placement, lighting, and color palette",
        f"video/sound.md | {sound_tokens} | Pacing, BPM, cuts per minute, and editast rules",
        f"video/x-pakuri.md | {pakuri_tokens} | Constants to copy vs variables to swap for promotion",
    ]
    if dissection.shots:
        map_lines.append(
            f"video/shots/*.md | {avg_shot_tokens} | Per-shot framing, camera, palette, and semantics"
        )
    tl_json_tokens = _estimate_tokens(timeline_json_path.read_text(encoding="utf-8"))
    map_lines.append(f"data/timeline.json | {tl_json_tokens} | Frame-accurate measured telemetry JSON")
    if dissection.editast_json_path and (package_dir / dissection.editast_json_path).exists():
        ed_tokens = _estimate_tokens((package_dir / dissection.editast_json_path).read_text(encoding="utf-8"))
        map_lines.append(f"{dissection.editast_json_path} | {ed_tokens} | editast Pydantic Edit AST JSON")
    if (package_dir / "frames").exists():
        map_lines.append("frames/ | - | Hook contact sheet, timeline sheet, and shot keyframes")

    desc = _clean_pipe(
        dissection.one_line_format
        or f"{dissection.duration_s:.1f}s {dissection.platform} video '{dissection.title}' with {len(dissection.shots)} shots ({dissection.cuts_per_minute:.0f} CPM)."
    )[:900]

    source_block: dict[str, Any] = {
        "file": Path(dissection.source_file).name,
        "duration": round(max(0.1, dissection.duration_s), 2),
        "size": f"{dissection.width}x{dissection.height}",
        "fps": round(dissection.fps, 2),
        "aspect": dissection.aspect,
    }
    if dissection.source_url:
        source_block["url"] = dissection.source_url

    l0_meta: dict[str, Any] = {
        "videomd": 1,
        "name": _valid_name(dissection.slug),
        "description": desc,
        "source": source_block,
        "shots": len(dissection.shots),
        "lang": "en",
        "made_mix": made_mix,
        "readers": ["tools", "model", "agent", "human"],
        "generator": {"name": "viral-pakuri", "version": __version__},
    }

    l1_body = "\n".join(
        [
            f"# {dissection.title}",
            "",
            desc,
            "",
            "```videomd-map",
            *map_lines,
            "```",
        ]
    )
    (package_dir / "VIDEO.md").write_text(_front_matter(l0_meta, l1_body), encoding="utf-8")

    # Validate against official `videomd` validator!
    try:
        errors = videomd.check(package_dir)
        err_strs = [str(e) for e in errors]
        return len(err_strs) == 0, err_strs
    except Exception as exc:
        return False, [f"videomd.check exception: {exc}"]

"""Hook Lab & Cross-Video Pakuri Blueprint synthesizer with per-shot provenance,
KO/EN language support, inline storyboard editing, and AI storyboard frame generation.
"""

from __future__ import annotations

import asyncio
import json
from collections import Counter
from pathlib import Path
from statistics import median
from typing import Any

from viral_pakuri.config import Settings, get_settings
from viral_pakuri.llm import LLMClient
from viral_pakuri.models import (
    HookVariant,
    PakuriBlueprint,
    ReferenceSummary,
    ResearchRun,
    StoryboardBeat,
    VideoDissection,
)
from viral_pakuri.storage import WorkspaceStore, make_id


def _aggregate_visual_metrics(dissections: list[VideoDissection]) -> tuple[dict[str, Any], dict[str, Any]]:
    if not dissections:
        return (
            {
                "target_cpm": 22.0,
                "first_cut_s": 1.6,
                "avg_shot_length_s": 2.6,
                "bpm": 118.0,
                "hook_window_s": 3.0,
            },
            {
                "palette": ["#141720", "#f4f6fb", "#e11d48", "#059669", "#94a3b8"],
                "dominant_shot_scale": "MCU (Medium Close-Up)",
                "primary_person_zone": "center",
                "lighting_style": "high-contrast",
                "color_temp": "neutral-warm",
                "caption_safe_zone": "bottom-third",
            },
        )

    cpms = [d.cuts_per_minute for d in dissections if d.cuts_per_minute > 0]
    asls = [d.avg_shot_length_s for d in dissections if d.avg_shot_length_s > 0]
    first_cuts = [d.hook.first_cut_s for d in dissections if d.hook.first_cut_s]
    bpms = [d.bpm for d in dissections if d.bpm]

    pal_counter: Counter[str] = Counter()
    zone_counter: Counter[str] = Counter()
    safe_counter: Counter[str] = Counter()
    for d in dissections:
        for sw in d.dominant_palette[:4]:
            pal_counter[sw.hex] += int(sw.share * 100)
        for s in d.shots:
            if s.framing.primary_zone and s.framing.primary_zone != "none":
                zone_counter[s.framing.primary_zone] += 1
            safe_counter[s.framing.caption_safe_zone] += 1

    scales = Counter(d.dominant_shot_scale for d in dissections if d.dominant_shot_scale)
    lights = Counter(d.dominant_lighting for d in dissections if d.dominant_lighting)
    temps = Counter(d.dominant_color_temp for d in dissections if d.dominant_color_temp)

    pacing = {
        "target_cpm": round(float(median(cpms)), 1) if cpms else 20.0,
        "first_cut_s": round(float(median(first_cuts)), 2) if first_cuts else 1.8,
        "avg_shot_length_s": round(float(median(asls)), 2) if asls else 2.8,
        "bpm": round(float(median(bpms)), 1) if bpms else None,
        "hook_window_s": 3.0,
    }
    visual_system = {
        "palette": [h for h, _ in pal_counter.most_common(5)] or ["#18181b", "#f4f4f5", "#e11d48"],
        "dominant_shot_scale": scales.most_common(1)[0][0] if scales else "MCU (Medium Close-Up)",
        "primary_person_zone": zone_counter.most_common(1)[0][0] if zone_counter else "center",
        "lighting_style": lights.most_common(1)[0][0] if lights else "balanced",
        "color_temp": temps.most_common(1)[0][0] if temps else "neutral",
        "caption_safe_zone": safe_counter.most_common(1)[0][0] if safe_counter else "bottom-third",
    }
    return pacing, visual_system


def _build_reference_summaries(dissections: list[VideoDissection], lang: str = "en") -> list[ReferenceSummary]:
    out: list[ReferenceSummary] = []
    for d in dissections:
        if lang == "ko":
            pace_desc = "빠른 컷" if d.cuts_per_minute >= 16 else "안정적 템포"
            strength = f"{d.hook.archetype} · {pace_desc}({d.cuts_per_minute:.0f} CPM) · {d.dominant_lighting}/{d.dominant_color_temp}"
        else:
            pace_desc = "fast cuts" if d.cuts_per_minute >= 16 else "steady tempo"
            strength = f"{d.hook.archetype} · {pace_desc} ({d.cuts_per_minute:.0f} CPM) · {d.dominant_lighting}/{d.dominant_color_temp}"
        out.append(
            ReferenceSummary(
                slug=d.slug,
                title=d.title,
                platform=d.platform,
                duration_s=d.duration_s,
                cuts_per_minute=d.cuts_per_minute,
                hook_archetype=d.hook.archetype,
                dominant_shot_scale=d.dominant_shot_scale,
                lighting=f"{d.dominant_lighting} · {d.dominant_color_temp}",
                palette=[c.hex for c in d.dominant_palette[:5]],
                key_strength=strength,
            )
        )
    return out


class PakuriSynthesizer:
    """Synthesizes cross-video formulas, shot-provenance hooks, editable storyboards, and AI storyboard images."""

    def __init__(
        self,
        settings: Settings | None = None,
        store: WorkspaceStore | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.store = store or WorkspaceStore(self.settings.resolve_workspace())
        self.llm = LLMClient(self.settings)

    def _build_llm_context(
        self,
        product_name: str,
        product_summary: str,
        target_audience: str,
        promo_goal: str,
        tone: str,
        research_run: ResearchRun | None,
        dissections: list[VideoDissection],
        pacing: dict[str, Any],
        visual: dict[str, Any],
    ) -> dict[str, Any]:
        research_ctx: dict[str, Any] = {}
        if research_run:
            research_ctx = {
                "intent_thesis": research_run.plan.intent_thesis,
                "audience_pains": research_run.plan.audience_pains,
                "visual_angles": research_run.plan.visual_angles,
                "top_outliers": [
                    {
                        "platform": it.platform,
                        "title": it.title,
                        "views": it.views,
                        "ratio": it.metrics.outlier_ratio,
                        "top_comments": it.top_comments[:2],
                    }
                    for it in research_run.outliers[:6]
                ],
            }
        dissection_ctx = [
            {
                "slug": d.slug,
                "title": d.title,
                "duration_s": d.duration_s,
                "aspect": d.aspect,
                "cpm": d.cuts_per_minute,
                "bpm": d.bpm,
                "dominant_scale": d.dominant_shot_scale,
                "dominant_lighting": d.dominant_lighting,
                "dominant_color_temp": d.dominant_color_temp,
                "palette": [c.hex for c in d.dominant_palette[:5]],
                "hook": {
                    "archetype": d.hook.archetype,
                    "first_cut_s": d.hook.first_cut_s,
                    "visual_event_0_3s": d.hook.visual_event_0_3s,
                    "audio_line_0_3s": d.hook.audio_line_0_3s,
                },
                "sample_shots": [
                    {
                        "shot": s.shot_number,
                        "time": f"{s.start_s}-{s.end_s}s",
                        "role": s.narrative_role,
                        "scale": s.framing.shot_scale,
                        "zone": s.framing.primary_zone,
                        "camera": s.camera.move,
                        "light": s.look.lighting_style,
                        "hex": s.look.palette[0].hex if s.look.palette else "",
                        "line": s.transcript_segment[:80],
                    }
                    for s in d.shots[:10]
                ],
                "pakuri_constants": d.pakuri_constants[:4],
            }
            for d in dissections
        ]
        return {
            "product": {
                "name": product_name,
                "summary": product_summary,
                "target_audience": target_audience,
                "promo_goal": promo_goal,
                "tone": tone,
            },
            "measured_pacing": pacing,
            "measured_visual_system": visual,
            "research": research_ctx,
            "dissections": dissection_ctx,
        }

    def _build_heuristic_hooks(
        self,
        product_name: str,
        product_summary: str,
        target_audience: str,
        pacing: dict[str, Any],
        visual: dict[str, Any],
        dissections: list[VideoDissection],
        language: str = "en",
    ) -> list[HookVariant]:
        pal_str = ", ".join(visual["palette"][:3])
        fc = pacing.get("first_cut_s", 1.8)
        d0 = dissections[0] if dissections else None
        d1 = dissections[1] if len(dissections) > 1 else d0
        s0 = d0.slug if d0 else ""
        s1 = d1.slug if d1 else s0
        t0 = d0.title[:40] if d0 else "Outlier Ref"
        t1 = d1.title[:40] if d1 else t0

        if language == "ko":
            return [
                HookVariant(
                    id="hook-1",
                    archetype="결과 선공개 훅 (0.8초 증명)",
                    hook_title="제품 이름 말하기 전에 완성된 결과부터 직격",
                    spoken_line=f"말로 설명 안 하겠습니다. {product_name}으로 10초 만에 끝나는 화면부터 보세요.",
                    on_screen_text="10초 만에 끝나는 결과",
                    visual_direction=f"완성 화면 풀샷으로 시작해 {fc}초에 인물로 하드 컷.",
                    person_placement=f"1번 샷: UI 풀스크린 → {fc}초 2번 샷: {visual['dominant_shot_scale']}, 중앙 상단 시선.",
                    camera_and_motion="결과 화면 1.0x→1.12x 펀치 줌인 후 고정 컷.",
                    color_and_lighting=f"{visual['lighting_style']} 조명, {visual['color_temp']} 톤, 팔레트 {pal_str}.",
                    audio_cue="0.1초 즉시 보이스 시작 + 첫 컷에 타격 SFX.",
                    psychological_trigger="시각적 결과 증명이 스크롤 반사 신경을 즉시 차단.",
                    inspired_by=t0,
                    source_slug=s0,
                    source_shot=1,
                    borrowed_element=f"{t0} #01 샷의 첫 {fc}초 빠른 시각 전환 차용",
                ),
                HookVariant(
                    id="hook-2",
                    archetype="고통 직격 / 역발상 훅",
                    hook_title="타겟이 매일 겪는 비효율을 첫 문장으로 찌르기",
                    spoken_line=f"아직도 감으로 홍보 영상 짜고 계세요? {target_audience} 대부분이 여기서 시간을 다 날립니다.",
                    on_screen_text="감으로 짜면 100% 망합니다",
                    visual_direction="카메라를 정면으로 보며 답답한 기존 탭 화면을 손으로 넘기는 컷.",
                    person_placement=f"인물 중앙 클로즈업(헤드룸 12%), 자막은 {visual['caption_safe_zone']}.",
                    camera_and_motion="핸드헬드 미세 전진 → 1.6초에 빨간 X 표시 컷.",
                    color_and_lighting=f"45° 측면 키라이트 + 대비 강조 ({pal_str}).",
                    audio_cue="BGM 없이 날것의 목소리로 시작 → 2초에 비트 드롭.",
                    psychological_trigger="내 이야기 같다는 공감과 손실 회피 심리 자극.",
                    inspired_by=t1,
                    source_slug=s1,
                    source_shot=min(2, d1.shot_count) if d1 and d1.shot_count else 1,
                    borrowed_element=f"{t1} 초반 문제 제기 호흡과 컷 타이밍 차용",
                ),
                HookVariant(
                    id="hook-3",
                    archetype="데이터 역설계 호기심 루프",
                    hook_title="저팔로워 떡상 수치로 권위와 호기심 동시 확보",
                    spoken_line=f"구독자 1천 명 채널이 조회수 500배 터진 이유, {product_name}으로 뜯어봤더니 딱 3가지였습니다.",
                    on_screen_text="조회수 500배 터진 공식 3가지",
                    visual_direction="실제 이상치 썸네일 3장이 0.4초씩 빠르게 지나간 뒤 대시보드 줌인.",
                    person_placement=f"좌측 삼분할 인물 + 우측 2/3 영역에 데이터/UI 배치.",
                    camera_and_motion="0.4초 간격 3연속 컷 몽타주 → 1.5초 안정 줌.",
                    color_and_lighting=f"{visual['lighting_style']} 톤, 포인트 컬러 {pal_str}.",
                    audio_cue="몽타주 컷마다 퍼커션 3연타 싱크.",
                    psychological_trigger="구체적 숫자(500배) + 미완성 루프(3가지)로 15초 시청 유지.",
                    inspired_by=t0,
                    source_slug=s0,
                    source_shot=min(3, d0.shot_count) if d0 and d0.shot_count else 1,
                    borrowed_element=f"{t0} #03 샷의 빠른 다중 컷 리듬 차용",
                ),
            ]

        return [
            HookVariant(
                id="hook-1",
                archetype="Visual Outcome First (0.8s Proof)",
                hook_title="Show the finished transformation before naming the product",
                spoken_line=f"Watch this finish in 10 seconds — zero guesswork. That's {product_name}.",
                on_screen_text="10 SECONDS. ZERO GUESSWORK.",
                visual_direction=f"Open full-bleed on the end result, hard cut at {fc}s to founder reacting.",
                person_placement=f"Shot 1: UI full-frame → Shot 2 ({fc}s): {visual['dominant_shot_scale']}, subject {visual['primary_person_zone']}.",
                camera_and_motion="Punch-in zoom (1.0x -> 1.12x) on outcome frame, then locked MCU.",
                color_and_lighting=f"{visual['lighting_style']} lighting, {visual['color_temp']} grade, tokens {pal_str}.",
                audio_cue="Voice starts at 0.1s + crisp bass hit on first cut.",
                psychological_trigger="Instant visual proof disarms ad blindness before the scroll reflex.",
                inspired_by=t0,
                source_slug=s0,
                source_shot=1,
                borrowed_element=f"Borrowed {fc}s opening cut cadence from {t0} #01",
            ),
            HookVariant(
                id="hook-2",
                archetype="Contrarian Pain Interrupt",
                hook_title="Call out the broken workflow your audience recognizes",
                spoken_line=f"Stop guessing hooks in 20 open tabs. Almost every {target_audience} does this backwards.",
                on_screen_text="YOU'RE DOING THIS BACKWARDS",
                visual_direction="Direct-to-lens opener cutting sharply to messy old workflow crossed out.",
                person_placement=f"CU/MCU centered with 12% headroom; captions in {visual['caption_safe_zone']}.",
                camera_and_motion="Handheld micro-push into lens; hard cut at 1.5s.",
                color_and_lighting=f"High-contrast 45-deg key light with palette {pal_str}.",
                audio_cue="Dry vocal cold open -> beat drops on cut.",
                psychological_trigger="Identity challenge + wasted-time pain locks attention.",
                inspired_by=t1,
                source_slug=s1,
                source_shot=min(2, d1.shot_count) if d1 and d1.shot_count else 1,
                borrowed_element=f"Borrowed opening tension & framing from {t1}",
            ),
            HookVariant(
                id="hook-3",
                archetype="Reverse-Engineering Curiosity Loop",
                hook_title="Lead with an undeniable outlier multiplier",
                spoken_line=f"How did a tiny channel pull 500x its median views? I reverse-engineered it with {product_name}.",
                on_screen_text="HOW TINY ACCOUNTS PULL 500×",
                visual_direction="3 rapid 0.4s outlier card flashes collapsing into live product X-Ray.",
                person_placement=f"Creator on third-line; chart/UI across opposite two-thirds.",
                camera_and_motion="Rapid 3-cut montage landing on smooth push-in.",
                color_and_lighting=f"{visual['lighting_style']} look with tokens {pal_str}.",
                audio_cue="3 percussion hits synced to each flash cut.",
                psychological_trigger="Concrete outlier number + open loop earns 20s retention.",
                inspired_by=t0,
                source_slug=s0,
                source_shot=min(3, d0.shot_count) if d0 and d0.shot_count else 1,
                borrowed_element=f"Borrowed multi-cut escalation rhythm from {t0} #03",
            ),
        ]

    def _build_heuristic_storyboard(
        self,
        product_name: str,
        product_summary: str,
        promo_goal: str,
        pacing: dict[str, Any],
        visual: dict[str, Any],
        dissections: list[VideoDissection],
        language: str = "en",
    ) -> list[StoryboardBeat]:
        pal = visual["palette"][:3]
        fc = pacing.get("first_cut_s", 1.8)
        slugs = [d.slug for d in dissections] or [""]
        titles = [d.title[:32] for d in dissections] or ["Reference"]

        def pick_src(idx: int) -> tuple[str, str, int]:
            di = idx % len(slugs)
            slug = slugs[di]
            title = titles[di]
            d = dissections[di] if dissections else None
            shot_n = min((idx + 1), d.shot_count) if (d and d.shot_count > 0) else 1
            return slug, title, shot_n

        specs = [
            (1, f"0.0s - {fc:.1f}s", fc, "hook", "CU / Proof", "zoom-in",
             f"시청자 시선을 붙잡는 결과 선공개 컷 ({product_name})" if language == "ko" else f"Instant outcome reveal of {product_name}",
             f"10초 만에 끝나는 결과부터 보여드릴게요." if language == "ko" else f"Watch {product_name} turn hours into 10 seconds.",
             "10초 만에 끝나는 결과" if language == "ko" else "HOURS → 10 SECONDS"),
            (2, f"{fc:.1f}s - 6.0s", round(6.0 - fc, 1), "setup", visual["dominant_shot_scale"], "handheld",
             "기존 방식의 답답함을 직격하는 인물 클로즈업" if language == "ko" else "Founder calling out the exact broken workflow",
             "지금까지 탭 20개 열어놓고 감으로 훅을 짰습니다." if language == "ko" else "Most teams waste hours guessing hooks from raw stats.",
             "감으로 짜는 시대는 끝" if language == "ko" else "STOP GUESSING"),
            (3, "6.0s - 13.0s", 7.0, "proof", "Screen + PiP", "zoom-in",
             f"{product_name} 핵심 동작을 1.2x 커서 줌으로 직관 증명: {product_summary[:60]}" if language == "ko" else f"Live walkthrough of {product_name}: {product_summary[:80]}",
             f"{product_name}에 주제만 넣으면 터진 이상치와 연출 공식을 바로 뜯어냅니다." if language == "ko" else f"Drop your product once and {product_name} extracts the exact winning formula.",
             "1클릭 자동 해부" if language == "ko" else "1-CLICK DISSECT"),
            (4, "13.0s - 20.0s", 7.0, "escalation", "Rapid 3-Cut", "whip",
             "컷 타이밍·인물 배치·색감 팔레트 3연속 하이라이트" if language == "ko" else "3 rapid cuts highlighting pacing, person framing, and hex palette",
             "자막 요약이 아니라 컷 타이밍, 인물 구도, 색감 코드까지 그대로 뽑습니다." if language == "ko" else "Not shallow summaries — exact cuts, framing, palette tokens, and hooks.",
             "컷 · 구도 · 색감 · 훅" if language == "ko" else "CUTS · FRAMING · PALETTE"),
            (5, "20.0s - 26.0s", 6.0, "payoff", "Split-Screen", "static",
             "좌측 원본 이상치 vs 우측 내 완성 대본/콘티 대비" if language == "ko" else "Side-by-side original outlier vs tailored promo storyboard",
             "원본의 장점만 섞어 바로 촬영할 스토리보드까지 완성됩니다." if language == "ko" else "Mix the best parts of winning hits into a shootable storyboard in minutes.",
             "바로 촬영 가능한 콘티" if language == "ko" else "READY TO SHOOT"),
            (6, "26.0s - 30.0s", 4.0, "cta", visual["dominant_shot_scale"], "zoom-in",
             f"정면 아이컨택 엔딩 + 명확한 행동 유도 ({promo_goal})" if language == "ko" else f"Direct eye-contact close with single CTA ({promo_goal})",
             f"지금 {product_name} 직접 써보세요. 링크는 아래에 있습니다." if language == "ko" else f"Try {product_name} now — link right below.",
             f"{product_name.upper()} 시작하기 →" if language == "ko" else f"TRY {product_name.upper()} →"),
        ]

        beats: list[StoryboardBeat] = []
        for idx, (bn, tr, dur, role, scale, cam, vis, script, osd) in enumerate(specs):
            slug, title, sn = pick_src(idx)
            borrowed = (
                f"{title} #{sn:02d} 샷의 {cam}·{scale} 연출 차용"
                if language == "ko"
                else f"Borrowed {cam} & {scale} pacing from {title} #{sn:02d}"
            )
            beats.append(
                StoryboardBeat(
                    beat_number=bn,
                    time_range=tr,
                    duration_s=dur,
                    narrative_role=role,
                    shot_scale=scale,
                    person_placement=f"{visual['primary_person_zone']} / {visual['caption_safe_zone']}",
                    camera_move=cam,
                    visual_action=vis,
                    spoken_script=script,
                    on_screen_text=osd,
                    color_tokens=pal,
                    audio_and_sfx="Synced beat hit on cut",
                    editing_note=f"Target {pacing.get('target_cpm', 20)} CPM",
                    source_slug=slug,
                    source_shot=sn,
                    borrowed_element=borrowed,
                    image_prompt=(
                        f"Editorial storyboard frame for {product_name} promo video, {scale} shot, "
                        f"{visual['lighting_style']} {visual['color_temp']} lighting, color palette {', '.join(pal)}: {vis}. "
                        "Clean modern cinematography, crisp composition, no watermark."
                    ),
                )
            )
        return beats

    async def generate_hooks_only(
        self,
        product_name: str,
        product_summary: str,
        target_audience: str = "tech builders and creators",
        promo_goal: str = "viral awareness and signups",
        tone: str = "sharp, authentic, high-retention",
        research_run: ResearchRun | None = None,
        dissections: list[VideoDissection] | None = None,
        count: int = 6,
        language: str = "en",
    ) -> list[HookVariant]:
        dissections = dissections or []
        pacing, visual = _aggregate_visual_metrics(dissections)
        if not self.llm.available:
            return self._build_heuristic_hooks(
                product_name, product_summary, target_audience, pacing, visual, dissections, language
            )[:count]

        ctx = self._build_llm_context(
            product_name, product_summary, target_audience, promo_goal, tone, research_run, dissections, pacing, visual
        )
        lang_rule = "Write ALL natural-language text in crisp, idiomatic Korean (한국어)." if language == "ko" else "Write in sharp English."
        valid_slugs = [d.slug for d in dissections]
        system = (
            "You are a senior creative director at a top viral launch studio. "
            f"{lang_rule}\n"
            f"Generate {count} distinct 0-3s Hook Variants adapted from the provided reference dissections.\n"
            f"Valid reference slugs: {valid_slugs}.\n"
            "For EVERY hook, explicitly cite which reference video (`source_slug`) and shot (`source_shot`, integer >= 1) "
            "you borrowed the mechanic from, and explain concisely in `borrowed_element` WHAT exact visual/hook tactic was stolen.\n"
            "Return strict JSON: {hook_variants: [{id, archetype, hook_title, time_window, spoken_line, on_screen_text, "
            "visual_direction, person_placement, camera_and_motion, color_and_lighting, audio_cue, psychological_trigger, "
            "inspired_by, source_slug, source_shot, borrowed_element}]}."
        )
        try:
            data = await self.llm.complete_json(
                system=system, user=json.dumps(ctx, ensure_ascii=False), temperature=0.45
            )
            variants = [
                HookVariant.model_validate(
                    {
                        **v,
                        "id": str(v.get("id") or f"hook-{i+1}"),
                        "source_slug": str(v.get("source_slug") or (valid_slugs[i % len(valid_slugs)] if valid_slugs else "")),
                        "source_shot": max(1, int(v.get("source_shot") or 1)),
                    }
                )
                for i, v in enumerate(data.get("hook_variants") or [])
                if isinstance(v, dict)
            ]
            if variants:
                return variants[:count]
        except Exception:
            pass
        return self._build_heuristic_hooks(
            product_name, product_summary, target_audience, pacing, visual, dissections, language
        )[:count]

    async def synthesize_blueprint(
        self,
        product_name: str,
        product_summary: str,
        target_audience: str = "tech builders and creators",
        promo_goal: str = "viral awareness and product signups",
        tone: str = "sharp, authentic, high-retention",
        research_run: ResearchRun | None = None,
        dissections: list[VideoDissection] | None = None,
        language: str = "en",
    ) -> PakuriBlueprint:
        dissections = dissections or []
        pacing, visual = _aggregate_visual_metrics(dissections)
        ref_summaries = _build_reference_summaries(dissections, lang=language)
        valid_slugs = [d.slug for d in dissections]

        formula_constants: list[str] = []
        formula_variables: list[str] = []
        adaptation_strategy: list[str] = []
        for d in dissections:
            formula_constants.extend(d.pakuri_constants[:2])
            formula_variables.extend(d.pakuri_variables[:2])

        cross_insights: dict[str, list[str]] = {"youtube": [], "reddit": [], "x": [], "tiktok": []}
        if research_run:
            for plat in ("youtube", "reddit", "x", "tiktok"):
                for it in [x for x in research_run.items if x.platform == plat][:3]:
                    cross_insights[plat].append(f"[{it.metrics.outlier_ratio:.1f}x | {it.views:,}v] {it.title[:90]}")

        hook_variants: list[HookVariant] = []
        storyboard: list[StoryboardBeat] = []
        platform_adaptations: dict[str, str] = {}

        if self.llm.available:
            ctx = self._build_llm_context(
                product_name, product_summary, target_audience, promo_goal, tone, research_run, dissections, pacing, visual
            )
            lang_rule = (
                "Write ALL copy (hooks, spoken lines, on-screen text, visual_action, borrowed_element, adaptation_strategy, platform_adaptations) "
                "in crisp, natural, shootable Korean (한국어). Keep `image_prompt` in vivid cinematic English for best image-model fidelity."
                if language == "ko"
                else "Write all copy in sharp, shootable English."
            )
            system = (
                "You are an elite viral launch director building a transparent 'Pakuri' Storyboard Blueprint.\n"
                f"{lang_rule}\n"
                f"Reference slugs provided: {valid_slugs}.\n"
                "CRITICAL REQUIREMENT (PROVENANCE): Distribute inspiration across the provided reference videos where appropriate. "
                "Every HookVariant AND every StoryboardBeat MUST specify `source_slug` (one of the reference slugs), "
                "`source_shot` (integer shot number from that reference's sample_shots), and `borrowed_element` "
                "(1 crisp sentence explaining WHAT exact technique/framing/cut/hook was borrowed from that shot and how it adapts to the user's product).\n"
                "Every StoryboardBeat MUST also include a vivid, concrete `image_prompt` (in English) describing the exact camera angle, subject, lighting, and color palette for generating a storyboard illustration.\n"
                "Return strict JSON with keys:\n"
                "- adaptation_strategy: [3-4 concise bullets explaining what we stole from each reference video and why]\n"
                "- formula_constants: [4-6 rules]\n"
                "- formula_variables: [4-5 slots]\n"
                "- hook_variants: 4 objects {id, archetype, hook_title, time_window, spoken_line, on_screen_text, visual_direction, person_placement, camera_and_motion, color_and_lighting, audio_cue, psychological_trigger, inspired_by, source_slug, source_shot, borrowed_element}\n"
                "- storyboard: 6 sequential beats {beat_number, time_range, duration_s, narrative_role, shot_scale, person_placement, camera_move, visual_action, spoken_script, on_screen_text, color_tokens, audio_and_sfx, editing_note, source_slug, source_shot, borrowed_element, image_prompt}\n"
                "- platform_adaptations: {youtube_shorts: string, x_video_post: string, reddit_native_post: string}"
            )
            try:
                data = await self.llm.complete_json(
                    system=system,
                    user=json.dumps(ctx, ensure_ascii=False),
                    temperature=0.4,
                    max_tokens=5500,
                )
                if data.get("adaptation_strategy"):
                    adaptation_strategy = [str(x) for x in data["adaptation_strategy"]][:5]
                if data.get("formula_constants"):
                    formula_constants = [str(x) for x in data["formula_constants"]][:8]
                if data.get("formula_variables"):
                    formula_variables = [str(x) for x in data["formula_variables"]][:8]
                hook_variants = [
                    HookVariant.model_validate(
                        {
                            **v,
                            "id": str(v.get("id") or f"hook-{i+1}"),
                            "source_slug": str(
                                v.get("source_slug")
                                if v.get("source_slug") in valid_slugs
                                else (valid_slugs[i % len(valid_slugs)] if valid_slugs else "")
                            ),
                            "source_shot": max(1, int(v.get("source_shot") or 1)),
                        }
                    )
                    for i, v in enumerate(data.get("hook_variants") or [])
                    if isinstance(v, dict)
                ]
                storyboard = [
                    StoryboardBeat.model_validate(
                        {
                            **b,
                            "beat_number": int(b.get("beat_number", i + 1)),
                            "duration_s": float(b.get("duration_s", 4.0)),
                            "color_tokens": [str(c) for c in (b.get("color_tokens") or visual["palette"][:3])],
                            "source_slug": str(
                                b.get("source_slug")
                                if b.get("source_slug") in valid_slugs
                                else (valid_slugs[i % len(valid_slugs)] if valid_slugs else "")
                            ),
                            "source_shot": max(1, int(b.get("source_shot") or 1)),
                        }
                    )
                    for i, b in enumerate(data.get("storyboard") or [])
                    if isinstance(b, dict)
                ]
                if isinstance(data.get("platform_adaptations"), dict):
                    platform_adaptations = {str(k): str(v) for k, v in data["platform_adaptations"].items()}
            except Exception:
                pass

        if not adaptation_strategy:
            if ref_summaries:
                adaptation_strategy = [
                    (
                        f"[{r.title[:30]}]에서 {r.key_strength} 요소를 가져와 조합"
                        if language == "ko"
                        else f"Borrowed {r.key_strength} from [{r.title[:30]}]"
                    )
                    for r in ref_summaries[:4]
                ]
            else:
                adaptation_strategy = [
                    "0–3초 즉각적 결과 증명 + 빠른 컷 전환 중심 구성" if language == "ko" else "0-3s visual proof + tight cut pacing"
                ]

        if not hook_variants:
            hook_variants = self._build_heuristic_hooks(
                product_name, product_summary, target_audience, pacing, visual, dissections, language
            )
        if not storyboard:
            storyboard = self._build_heuristic_storyboard(
                product_name, product_summary, promo_goal, pacing, visual, dissections, language
            )
        if not platform_adaptations:
            platform_adaptations = (
                {
                    "youtube_shorts": f"9:16 세로, 분당 {pacing['target_cpm']}컷, 첫 컷 {pacing['first_cut_s']}초, 하단 세이프존 굵은 자막.",
                    "x_video_post": "음소거 자동재생 기준 0–2초에 큰 자막 + UI 모션부터 시작, 본문 트윗은 2줄 역발상 훅.",
                    "reddit_native_post": "광고 톤 제거, 실제 문제 해결 과정과 구체적 숫자 중심 20초 데모 클립 첨부.",
                }
                if language == "ko"
                else {
                    "youtube_shorts": f"9:16 vertical, {pacing['target_cpm']} CPM, first cut {pacing['first_cut_s']}s, bold captions in {visual['caption_safe_zone']}.",
                    "x_video_post": "Mute-first visual opening (0-2s kinetic text + UI motion) paired with a 2-line contrarian hook tweet.",
                    "reddit_native_post": "Strip ad tone; lead with community pain point, concrete metrics, and a 20s raw demo clip.",
                }
            )

        bp = PakuriBlueprint(
            blueprint_id=make_id("bp", product_name),
            product_name=product_name,
            product_summary=product_summary,
            target_audience=target_audience,
            promo_goal=promo_goal,
            source_run_id=research_run.run_id if research_run else None,
            source_dissections=valid_slugs,
            language=language,
            reference_summaries=ref_summaries,
            adaptation_strategy=adaptation_strategy,
            formula_constants=list(dict.fromkeys(formula_constants)),
            formula_variables=list(dict.fromkeys(formula_variables)),
            cross_platform_insights=cross_insights,
            recommended_pacing=pacing,
            recommended_visual_system=visual,
            hook_variants=hook_variants,
            storyboard=storyboard,
            platform_adaptations=platform_adaptations,
        )

        formula_md = self._render_formula_md(bp, dissections)
        blueprint_md = self._render_blueprint_md(bp)
        self.store.save_blueprint(bp, formula_md=formula_md, blueprint_md=blueprint_md)
        return bp

    def save_edited_blueprint(self, bp: PakuriBlueprint) -> PakuriBlueprint:
        """Persist user-edited hooks/storyboard beats and regenerate markdown exports."""
        # Re-number beats sequentially
        for i, b in enumerate(bp.storyboard, start=1):
            b.beat_number = i
        dissections = []
        for slug in bp.source_dissections:
            try:
                dissections.append(self.store.load_dissection(slug))
            except Exception:
                pass
        formula_md = self._render_formula_md(bp, dissections)
        blueprint_md = self._render_blueprint_md(bp)
        self.store.save_blueprint(bp, formula_md=formula_md, blueprint_md=blueprint_md)
        return bp

    async def generate_beat_image(
        self,
        blueprint_id: str,
        beat_number: int,
        custom_prompt: str | None = None,
        use_reference_style: bool = True,
    ) -> PakuriBlueprint:
        """Generate a storyboard illustration for a specific beat using OpenRouter image model."""
        bp = self.store.load_blueprint(blueprint_id)
        beat = next((b for b in bp.storyboard if b.beat_number == beat_number), None)
        if not beat:
            raise ValueError(f"Beat #{beat_number} not found in blueprint {blueprint_id}")

        if custom_prompt and custom_prompt.strip():
            beat.image_prompt = custom_prompt.strip()

        base_prompt = beat.image_prompt or (
            f"Clean cinematic storyboard frame for {bp.product_name} promo video. "
            f"Shot scale: {beat.shot_scale}. Camera: {beat.camera_move}. "
            f"Scene: {beat.visual_action}. On-screen vibe: {beat.on_screen_text}. "
            f"Color palette: {', '.join(beat.color_tokens)}."
        )

        ref_img: Path | None = None
        if use_reference_style and beat.source_slug:
            cand = self.store.dissections_dir / beat.source_slug / "frames" / f"shot_{beat.source_shot:02d}.jpg"
            if not cand.exists():
                cand = self.store.dissections_dir / beat.source_slug / "frames" / "shot_01.jpg"
            if cand.exists():
                ref_img = cand

        full_prompt = (
            f"Generate a clean, modern, high-craft commercial storyboard frame (16:9 widescreen, sharp photography/UI style, no watermarks, no gibberish text). "
            f"Scene brief: {base_prompt} "
            f"Product being promoted: {bp.product_name} ({bp.product_summary}). "
            + (
                "Use the attached reference frame strictly for composition, camera framing, lighting mood, and color grading style — replace the subject and content completely for the new product."
                if ref_img
                else ""
            )
        )

        out_rel = f"frames/beat_{beat.beat_number:02d}.jpg"
        out_abs = self.store.blueprints_dir / bp.blueprint_id / out_rel
        await self.llm.generate_image(prompt=full_prompt, out_path=out_abs, reference_image=ref_img)
        beat.generated_image_path = out_rel
        return self.save_edited_blueprint(bp)

    async def generate_all_beat_images(self, blueprint_id: str) -> PakuriBlueprint:
        bp = self.store.load_blueprint(blueprint_id)
        sem = asyncio.Semaphore(3)

        async def _one(bn: int) -> None:
            async with sem:
                try:
                    await self.generate_beat_image(blueprint_id, bn)
                except Exception:
                    pass

        # Run sequentially-safe persistence by generating image files in parallel then saving once
        async def _gen_file(beat: StoryboardBeat) -> tuple[int, str | None]:
            async with sem:
                base_prompt = beat.image_prompt or (
                    f"Clean cinematic storyboard frame for {bp.product_name}: {beat.visual_action}. "
                    f"Scale: {beat.shot_scale}. Palette: {', '.join(beat.color_tokens)}."
                )
                ref_img: Path | None = None
                if beat.source_slug:
                    cand = self.store.dissections_dir / beat.source_slug / "frames" / f"shot_{beat.source_shot:02d}.jpg"
                    if not cand.exists():
                        cand = self.store.dissections_dir / beat.source_slug / "frames" / "shot_01.jpg"
                    if cand.exists():
                        ref_img = cand
                full_prompt = (
                    f"Clean high-craft commercial storyboard frame (16:9, no watermarks, no gibberish text). "
                    f"Scene: {base_prompt}. Product: {bp.product_name}. "
                    + ("Match composition and lighting style of the reference image while replacing content for the new product." if ref_img else "")
                )
                out_rel = f"frames/beat_{beat.beat_number:02d}.jpg"
                out_abs = self.store.blueprints_dir / bp.blueprint_id / out_rel
                try:
                    await self.llm.generate_image(prompt=full_prompt, out_path=out_abs, reference_image=ref_img)
                    return beat.beat_number, out_rel
                except Exception:
                    return beat.beat_number, beat.generated_image_path

        results = await asyncio.gather(*[_gen_file(b) for b in bp.storyboard])
        by_bn = dict(results)
        for b in bp.storyboard:
            if by_bn.get(b.beat_number):
                b.generated_image_path = by_bn[b.beat_number]
        return self.save_edited_blueprint(bp)

    def _render_formula_md(self, bp: PakuriBlueprint, dissections: list[VideoDissection]) -> str:
        lines = [
            f"# Cross-Outlier Viral Formula: {bp.product_name}",
            "",
            f"- **Blueprint ID**: `{bp.blueprint_id}`",
            f"- **Dissected Videos ({len(dissections)})**: {', '.join(f'`{d.slug}`' for d in dissections) or 'none'}",
            "",
            "## Adaptation Strategy (What We Borrowed From Each Best Case)",
            *[f"- {a}" for a in bp.adaptation_strategy],
            "",
            "## Measured Pacing & Visual System",
            f"- **Target CPM**: {bp.recommended_pacing.get('target_cpm')} | **First Cut**: {bp.recommended_pacing.get('first_cut_s')}s",
            f"- **Palette**: {', '.join(f'`{c}`' for c in bp.recommended_visual_system.get('palette', []))}",
            "",
            "## Constants",
            *[f"- {c}" for c in bp.formula_constants],
            "",
            "## Variables",
            *[f"- {v}" for v in bp.formula_variables],
        ]
        return "\n".join(lines) + "\n"

    def _render_blueprint_md(self, bp: PakuriBlueprint) -> str:
        lines = [
            f"# Promo Pakuri Storyboard: {bp.product_name}",
            "",
            f"> {bp.product_summary}",
            "",
            "## Adaptation Strategy",
            *[f"- {a}" for a in bp.adaptation_strategy],
            "",
            "## 0–3s Hooks",
            "",
        ]
        for hv in bp.hook_variants:
            lines += [
                f"### {hv.id.upper()}: {hv.archetype} — {hv.hook_title}",
                f"- **Borrowed From**: `{hv.source_slug}` #{hv.source_shot:02d} — {hv.borrowed_element or hv.inspired_by}",
                f"- **Spoken**: \"{hv.spoken_line}\"",
                f"- **On-Screen**: `{hv.on_screen_text}`",
                f"- **Visual**: {hv.visual_direction}",
                f"- **Framing**: {hv.person_placement} | **Camera**: {hv.camera_and_motion}",
                "",
            ]

        lines += ["## Visual Storyboard", ""]
        for beat in bp.storyboard:
            lines += [
                f"### Scene {beat.beat_number:02d} ({beat.time_range}) — `{beat.narrative_role.upper()}`",
                f"- **Borrowed From**: `{beat.source_slug}` #{beat.source_shot:02d} — {beat.borrowed_element}",
                f"- **Spoken**: \"{beat.spoken_script}\"",
                f"- **On-Screen**: `{beat.on_screen_text}`",
                f"- **Visual**: {beat.visual_action}",
                f"- **Framing/Camera**: {beat.shot_scale} · {beat.camera_move}",
                f"- **Image Prompt**: {beat.image_prompt}",
                "",
            ]
        return "\n".join(lines)

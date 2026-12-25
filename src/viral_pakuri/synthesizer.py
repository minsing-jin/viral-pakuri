"""Hook Lab & Cross-Video Pakuri Blueprint synthesizer (`formula.md` + `promo-blueprint.md`)."""

from __future__ import annotations

import json
from collections import Counter
from statistics import median
from typing import Any

from viral_pakuri.config import Settings, get_settings
from viral_pakuri.llm import LLMClient
from viral_pakuri.models import (
    HookVariant,
    PakuriBlueprint,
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
                "palette": ["#141720", "#f4f6fb", "#ff5a36", "#22c55e", "#94a3b8"],
                "dominant_shot_scale": "MCU (Medium Close-Up)",
                "primary_person_zone": "center / upper-third",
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
        "palette": [h for h, _ in pal_counter.most_common(5)] or ["#18181b", "#f4f4f5", "#f97316"],
        "dominant_shot_scale": scales.most_common(1)[0][0] if scales else "MCU (Medium Close-Up)",
        "primary_person_zone": zone_counter.most_common(1)[0][0] if zone_counter else "center",
        "lighting_style": lights.most_common(1)[0][0] if lights else "balanced",
        "color_temp": temps.most_common(1)[0][0] if temps else "neutral",
        "caption_safe_zone": safe_counter.most_common(1)[0][0] if safe_counter else "bottom-third",
    }
    return pacing, visual_system


class PakuriSynthesizer:
    """Synthesizes cross-video formulas, tailored hook variants, and shot-by-shot promo blueprints."""

    def __init__(
        self,
        settings: Settings | None = None,
        store: WorkspaceStore | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.store = store or WorkspaceStore(self.settings.resolve_workspace())
        self.llm = LLMClient(self.settings)

    def _build_heuristic_hooks(
        self,
        product_name: str,
        product_summary: str,
        target_audience: str,
        pacing: dict[str, Any],
        visual: dict[str, Any],
        research_run: ResearchRun | None,
        dissections: list[VideoDissection],
    ) -> list[HookVariant]:
        pal_str = ", ".join(visual["palette"][:3])
        fc = pacing.get("first_cut_s", 1.6)
        pain = (
            research_run.plan.audience_pains[0]
            if (research_run and research_run.plan.audience_pains)
            else f"wasting hours solving what {product_name} automates"
        )
        ref_label = dissections[0].title[:50] if dissections else "Cross-platform outlier formula"

        return [
            HookVariant(
                id="hook-1",
                archetype="Visual Outcome First (0.8s Proof)",
                hook_title="Show the finished transformation before saying the product name",
                spoken_line=f"Watch this finish in 10 seconds — no templates, no guesswork. That's {product_name}.",
                on_screen_text="10 SECONDS. ZERO GUESSWORK.",
                visual_direction=f"Open straight on full-bleed result screen/clip, hard cut at {fc}s to creator reacting.",
                person_placement=f"Shot 1: B-roll UI full-frame → Shot 2 ({fc}s): {visual['dominant_shot_scale']}, subject in {visual['primary_person_zone']}, eye-line at upper third.",
                camera_and_motion="Fast punch-in zoom (1.0x -> 1.12x) on outcome frame, then locked MCU.",
                color_and_lighting=f"{visual['lighting_style']} lighting, {visual['color_temp']} grade, accent tokens {pal_str}.",
                audio_cue="Crisp whoosh + bass hit on first cut; voice starts at 0.1s with zero dead air.",
                psychological_trigger="Instant visual proof eliminates skepticism before the scroll reflex fires.",
                inspired_by=ref_label,
            ),
            HookVariant(
                id="hook-2",
                archetype="Contrarian Pattern Interrupt",
                hook_title="Call out the broken mainstream habit your audience recognizes",
                spoken_line=f"Stop doing {pain}. Almost every {target_audience} gets this backwards.",
                on_screen_text="YOU'RE DOING THIS BACKWARDS",
                visual_direction="Subject enters frame abruptly or leans toward lens holding/pointing at a crossed-out old workflow.",
                person_placement=f"CU/MCU centered with 12% headroom; bold caption placed in {visual['caption_safe_zone']}.",
                camera_and_motion="Handheld micro-push into lens for urgency; cut to red-crossed workflow at 1.4s.",
                color_and_lighting=f"High-contrast key light from 45° side, subtle warm/cool separation ({pal_str}).",
                audio_cue="Record-scratch / sharp click SFX at 0.0s, immediate vocal delivery.",
                psychological_trigger="Identity challenge + fear of wasting effort triggers retention to learn the fix.",
                inspired_by=ref_label,
            ),
            HookVariant(
                id="hook-3",
                archetype="Pain-Quote Confession (Reddit-Native)",
                hook_title="Open with a real community frustration screenshot",
                spoken_line=f"Someone on Reddit asked why {pain} is still broken — so I built {product_name} to kill it.",
                on_screen_text="\"WHY IS THIS STILL SO HARD?\"",
                visual_direction="Floating highlighted Reddit/X comment card pops over blurred workspace, snaps into live product demo.",
                person_placement="PiP talking-head in lower-right or left-third (18% frame area) pointing up at the quote card.",
                camera_and_motion="Card springs in with 6-frame ease-out; screen zooms 1.25x onto the key pain line.",
                color_and_lighting=f"Clean dark-mode UI contrast against {visual['color_temp']} key-lit creator face.",
                audio_cue="Pop UI SFX on quote card highlight + rising synth swell into demo.",
                psychological_trigger="Social proof + authentic founder-builder narrative bypasses ad blindness.",
                inspired_by=ref_label,
            ),
            HookVariant(
                id="hook-4",
                archetype="Split-Screen Before / After",
                hook_title="Simultaneous old painful process vs. new effortless outcome",
                spoken_line=f"Left side took 4 hours. Right side took 40 seconds with {product_name}.",
                on_screen_text="4 HOURS vs. 40 SECONDS",
                visual_direction="50/50 vertical or horizontal split; left side desaturated & chaotic, right side crisp & vibrant.",
                person_placement="Centered divider bar; creator appears at 2.2s in MCU bridging both halves.",
                camera_and_motion="Left side 4x timelapse; right side smooth 60fps real-time motion.",
                color_and_lighting=f"Desaturated cool left vs. rich {visual['color_temp']} right using {pal_str}.",
                audio_cue="Frantic keyboard clatter on left → clean chime + rhythmic beat drop on right.",
                psychological_trigger="Immediate contrast delta communicates value proposition even on mute.",
                inspired_by=ref_label,
            ),
            HookVariant(
                id="hook-5",
                archetype="Reverse-Engineering Curiosity Loop",
                hook_title="Tease a surprising metric or hidden mechanism",
                spoken_line=f"I analyzed 50 breakout examples to figure out why tiny accounts beat giants — here is the exact blueprint inside {product_name}.",
                on_screen_text="HOW TINY ACCOUNTS BEAT GIANTS",
                visual_direction="Rapid 0.4s montage of 4 real outlier thumbnails/charts collapsing into a single blueprint diagram.",
                person_placement=f"Creator framed in {visual['primary_person_zone']} on third-line with chart graphic occupying opposite two-thirds.",
                camera_and_motion="Rapid 3-cut montage (0.0s, 0.5s, 1.0s) landing on steady push-in at 1.5s.",
                color_and_lighting=f"{visual['lighting_style']} studio look with crisp rim light and palette {pal_str}.",
                audio_cue="3 synced percussion hits matching the 3 montage cuts.",
                psychological_trigger="Open curiosity gap + data authority earns the next 20 seconds of watch time.",
                inspired_by=ref_label,
            ),
            HookVariant(
                id="hook-6",
                archetype="Silent Visual Hook (Mute-First)",
                hook_title="Pure visual motion & bold kinetic type designed for muted X/Reddit autoplay",
                spoken_line=f"No fluff — here is exactly what {product_name} outputs in one command.",
                on_screen_text=f"1 COMMAND → FULL {product_name.upper()} OUTPUT",
                visual_direction="Big crisp terminal/UI cursor executes a single command; real output cascades instantaneously on screen.",
                person_placement="Full-frame UI with optional creator cutaway at 2.6s for human trust.",
                camera_and_motion="Tight crop tracking cursor -> pull-back reveal of complete structured result.",
                color_and_lighting=f"High-contrast editorial palette {pal_str}; zero visual clutter outside focal box.",
                audio_cue="Tactile mechanical keypress + subtle sub-drop on result reveal.",
                psychological_trigger="Works 100% muted in X/Reddit feeds where 70%+ autoplay without sound.",
                inspired_by=ref_label,
            ),
        ]

    def _build_heuristic_storyboard(
        self,
        product_name: str,
        product_summary: str,
        promo_goal: str,
        pacing: dict[str, Any],
        visual: dict[str, Any],
    ) -> list[StoryboardBeat]:
        pal = visual["palette"][:3]
        zone = visual["primary_person_zone"]
        scale = visual["dominant_shot_scale"]
        fc = pacing.get("first_cut_s", 1.6)
        return [
            StoryboardBeat(
                beat_number=1,
                time_range=f"0.0s - {fc:.1f}s",
                duration_s=fc,
                narrative_role="hook",
                shot_scale="CU / Full-Bleed Proof",
                person_placement=f"Result graphic full-bleed; caption in {visual['caption_safe_zone']}",
                camera_move="zoom-in",
                visual_action=f"Instant outcome reveal of {product_name} working in real time.",
                spoken_script=f"Watch how {product_name} turns hours of guesswork into a 60-second blueprint.",
                on_screen_text="HOURS → 60 SECONDS",
                color_tokens=pal,
                audio_and_sfx="Immediate vocal start + crisp impact hit at cut.",
                editing_note=f"Hard cut right at {fc:.1f}s — zero intro logo or greeting.",
            ),
            StoryboardBeat(
                beat_number=2,
                time_range=f"{fc:.1f}s - 5.0s",
                duration_s=round(5.0 - fc, 1),
                narrative_role="setup",
                shot_scale=scale,
                person_placement=f"Subject on {zone}, 12-15% headroom, eye-line upper third",
                camera_move="handheld",
                visual_action="Creator names the exact frustration from Reddit/X audience pain points.",
                spoken_script=f"Most people spend all week guessing hooks and visuals because tools only give raw metrics.",
                on_screen_text="METRICS ≠ BLUEPRINT",
                color_tokens=pal,
                audio_and_sfx="Subtle rhythmic beat enters under voice.",
                editing_note="Cut on word emphasis; add 1.08x punch-in mid-sentence.",
            ),
            StoryboardBeat(
                beat_number=3,
                time_range="5.0s - 11.0s",
                duration_s=6.0,
                narrative_role="proof",
                shot_scale="Screen Capture + PiP",
                person_placement="Creator PiP bottom-left (16% area); main UI centered",
                camera_move="zoom-in",
                visual_action=f"Live walkthrough of {product_name}'s core step: {product_summary[:110]}.",
                spoken_script=f"With {product_name}, you feed your goal once and it extracts the exact structure automatically.",
                on_screen_text="STEP 1: INPUT → EXTRACT",
                color_tokens=pal,
                audio_and_sfx="UI click SFX synced to cursor transitions.",
                editing_note="Tightly crop screen so text is legible on mobile 9:16.",
            ),
            StoryboardBeat(
                beat_number=4,
                time_range="11.0s - 18.0s",
                duration_s=7.0,
                narrative_role="escalation",
                shot_scale="Rapid 3-Shot Montage",
                person_placement="Alternating UI detail cards + creator MCU reaction",
                camera_move="whip",
                visual_action="Highlight 3 high-craft details: outlier lift, framing/palette breakdown, and ready-to-shoot hooks.",
                spoken_script="Not just summaries — exact cut timing, person framing, color tokens, and tailored hooks.",
                on_screen_text="CUTS · FRAMING · PALETTE · HOOKS",
                color_tokens=pal,
                audio_and_sfx="3 synced percussion hits on each feature reveal.",
                editing_note=f"Target {pacing.get('target_cpm', 22)} CPM rhythm here to prevent mid-video drop-off.",
            ),
            StoryboardBeat(
                beat_number=5,
                time_range="18.0s - 25.0s",
                duration_s=7.0,
                narrative_role="payoff",
                shot_scale="Split-Screen Result",
                person_placement="Output blueprint left / live execution right",
                camera_move="static",
                visual_action="Show concrete finished promotional asset created using the output.",
                spoken_script="In under two minutes, you go from blank page to a repeatable, data-backed promo plan.",
                on_screen_text="READY TO EXECUTE",
                color_tokens=pal,
                audio_and_sfx="Beat peaks into clean resolution.",
                editing_note="Hold 1.5s on the clearest visual artifact so viewers can pause/read.",
            ),
            StoryboardBeat(
                beat_number=6,
                time_range="25.0s - 30.0s",
                duration_s=5.0,
                narrative_role="cta",
                shot_scale=scale,
                person_placement=f"Subject centered, direct eye contact, CTA badge in {visual['caption_safe_zone']}",
                camera_move="zoom-in",
                visual_action=f"Clear single call-to-action aligned with goal: {promo_goal}.",
                spoken_script=f"Try {product_name} yourself — link is right below, and drop your niche if you want a teardown.",
                on_screen_text=f"TRY {product_name.upper()} → LINK BELOW",
                color_tokens=pal,
                audio_and_sfx="Clean outro hit + 0.3s loop bridge back to opening line.",
                editing_note="End with zero fade-out; design last 0.5s to seamlessly loop into 0.0s.",
            ),
        ]

    async def generate_hooks_only(
        self,
        product_name: str,
        product_summary: str,
        target_audience: str = "builders and creators",
        promo_goal: str = "viral awareness and signups",
        tone: str = "sharp, authentic, high-retention",
        research_run: ResearchRun | None = None,
        dissections: list[VideoDissection] | None = None,
        count: int = 6,
    ) -> list[HookVariant]:
        dissections = dissections or []
        pacing, visual = _aggregate_visual_metrics(dissections)
        if not self.llm.available:
            return self._build_heuristic_hooks(
                product_name, product_summary, target_audience, pacing, visual, research_run, dissections
            )[:count]

        context_payload = self._build_llm_context(
            product_name, product_summary, target_audience, promo_goal, tone, research_run, dissections, pacing, visual
        )
        system = (
            "You are a viral short-form & promotional creative director. "
            f"Generate {count} distinct, immediately shootable 0-3 second Hook Variants tailored to the user's product, "
            "grounded in the measured outlier research and dissected video telemetry.\n"
            "Return strict JSON: {hook_variants: [{id, archetype, hook_title, time_window, spoken_line, on_screen_text, "
            "visual_direction, person_placement, camera_and_motion, color_and_lighting, audio_cue, psychological_trigger, inspired_by}]}.\n"
            "Make every field hyper-specific (exact words to say, exact person placement/shot scale, exact hex colors from measured palette, exact cut timing)."
        )
        try:
            data = await self.llm.complete_json(
                system=system, user=json.dumps(context_payload, ensure_ascii=False), temperature=0.5
            )
            variants = [
                HookVariant.model_validate(
                    {**v, "id": str(v.get("id") or f"hook-{i+1}")}
                )
                for i, v in enumerate(data.get("hook_variants") or [])
                if isinstance(v, dict)
            ]
            if variants:
                return variants[:count]
        except Exception:
            pass
        return self._build_heuristic_hooks(
            product_name, product_summary, target_audience, pacing, visual, research_run, dissections
        )[:count]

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
                        "follower_leverage": it.metrics.follower_leverage,
                        "top_comments": it.top_comments[:2],
                    }
                    for it in research_run.outliers[:8]
                ],
                "top_performers": [
                    {"platform": it.platform, "title": it.title, "views": it.views}
                    for it in research_run.top_performers[:6]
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
                "hook": d.hook.model_dump(),
                "pakuri_constants": d.pakuri_constants,
                "pakuri_variables": d.pakuri_variables,
                "visual_grammar": d.visual_grammar_notes,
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

    async def synthesize_blueprint(
        self,
        product_name: str,
        product_summary: str,
        target_audience: str = "tech builders and creators",
        promo_goal: str = "viral awareness and product signups",
        tone: str = "sharp, authentic, high-retention",
        research_run: ResearchRun | None = None,
        dissections: list[VideoDissection] | None = None,
    ) -> PakuriBlueprint:
        dissections = dissections or []
        pacing, visual = _aggregate_visual_metrics(dissections)

        formula_constants: list[str] = []
        formula_variables: list[str] = []
        for d in dissections:
            formula_constants.extend(d.pakuri_constants[:3])
            formula_variables.extend(d.pakuri_variables[:3])
        if not formula_constants:
            formula_constants = [
                f"Cut within first {pacing['first_cut_s']}s; keep overall rhythm near {pacing['target_cpm']} CPM.",
                f"Anchor creator framing at {visual['dominant_shot_scale']} ({visual['primary_person_zone']}) with {visual['lighting_style']} lighting.",
                f"Maintain cohesive palette ({', '.join(visual['palette'][:4])}) and place kinetic captions in {visual['caption_safe_zone']}.",
            ]
        if not formula_variables:
            formula_variables = [
                "0-3s pain/curiosity hook tailored to target audience language from Reddit/X.",
                f"Middle proof segment showcasing {product_name}'s clearest visual transformation.",
                f"Closing CTA aligned to '{promo_goal}'.",
            ]

        cross_insights: dict[str, list[str]] = {"youtube": [], "reddit": [], "x": []}
        if research_run:
            for plat in ("youtube", "reddit", "x"):
                p_items = [it for it in research_run.items if it.platform == plat][:4]
                for it in p_items:
                    cross_insights[plat].append(
                        f"[{it.metrics.outlier_ratio:.1f}x | {it.views:,}v] {it.title[:100]}"
                    )

        hook_variants: list[HookVariant] = []
        storyboard: list[StoryboardBeat] = []
        platform_adaptations: dict[str, str] = {}

        if self.llm.available:
            ctx = self._build_llm_context(
                product_name, product_summary, target_audience, promo_goal, tone, research_run, dissections, pacing, visual
            )
            system = (
                "You are an elite viral creative director synthesizing a complete, agent-executable 'Pakuri' Promotion Blueprint.\n"
                "Ground every decision in the measured video telemetry (cuts/min, first cut, framing/person placement, hex palette, lighting) "
                "and cross-platform outlier research.\n"
                "Return strict JSON with keys:\n"
                "- formula_constants: [5-7 concrete structural & visual rules to copy]\n"
                "- formula_variables: [4-6 product-specific slots to customize]\n"
                "- hook_variants: 6 objects {id, archetype, hook_title, time_window, spoken_line, on_screen_text, visual_direction, person_placement, camera_and_motion, color_and_lighting, audio_cue, psychological_trigger, inspired_by}\n"
                "- storyboard: 6-8 sequential beats {beat_number, time_range, duration_s, narrative_role, shot_scale, person_placement, camera_move, visual_action, spoken_script, on_screen_text, color_tokens, audio_and_sfx, editing_note}\n"
                "- platform_adaptations: {youtube_shorts: string, x_video_post: string, reddit_native_post: string}"
            )
            try:
                data = await self.llm.complete_json(
                    system=system,
                    user=json.dumps(ctx, ensure_ascii=False),
                    temperature=0.4,
                    max_tokens=5000,
                )
                if data.get("formula_constants"):
                    formula_constants = [str(x) for x in data["formula_constants"]][:8]
                if data.get("formula_variables"):
                    formula_variables = [str(x) for x in data["formula_variables"]][:8]
                hook_variants = [
                    HookVariant.model_validate({**v, "id": str(v.get("id") or f"hook-{i+1}")})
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
                        }
                    )
                    for i, b in enumerate(data.get("storyboard") or [])
                    if isinstance(b, dict)
                ]
                if isinstance(data.get("platform_adaptations"), dict):
                    platform_adaptations = {
                        str(k): str(v) for k, v in data["platform_adaptations"].items()
                    }
            except Exception:
                pass

        if not hook_variants:
            hook_variants = self._build_heuristic_hooks(
                product_name, product_summary, target_audience, pacing, visual, research_run, dissections
            )
        if not storyboard:
            storyboard = self._build_heuristic_storyboard(
                product_name, product_summary, promo_goal, pacing, visual
            )
        if not platform_adaptations:
            platform_adaptations = {
                "youtube_shorts": (
                    f"9:16 vertical, {pacing['target_cpm']} CPM, first cut at {pacing['first_cut_s']}s, "
                    f"bold kinetic captions in {visual['caption_safe_zone']}, seamless 0.5s audio loop."
                ),
                "x_video_post": (
                    "Mute-first visual opening (0-2s bold kinetic headline + UI motion), pair with a punchy 2-line contrarian hook tweet + GitHub/product link in reply."
                ),
                "reddit_native_post": (
                    "Strip marketing hype; lead with the exact community pain point, share behind-the-scenes breakdown & concrete numbers, attach a 20s no-fluff demo clip."
                ),
            }

        bp = PakuriBlueprint(
            blueprint_id=make_id("bp", product_name),
            product_name=product_name,
            product_summary=product_summary,
            target_audience=target_audience,
            promo_goal=promo_goal,
            source_run_id=research_run.run_id if research_run else None,
            source_dissections=[d.slug for d in dissections],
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

    def _render_formula_md(self, bp: PakuriBlueprint, dissections: list[VideoDissection]) -> str:
        lines = [
            f"# Cross-Outlier Viral Formula: {bp.product_name}",
            "",
            f"- **Blueprint ID**: `{bp.blueprint_id}`",
            f"- **Source Research Run**: `{bp.source_run_id or 'none'}`",
            f"- **Dissected Videos ({len(dissections)})**: {', '.join(f'`{d.slug}`' for d in dissections) or 'none'}",
            "",
            "## 1. Measured Pacing & Visual System",
            "",
            f"- **Target Cuts/Min**: {bp.recommended_pacing.get('target_cpm')} CPM",
            f"- **First Cut Timing**: {bp.recommended_pacing.get('first_cut_s')}s",
            f"- **Avg Shot Length**: {bp.recommended_pacing.get('avg_shot_length_s')}s",
            f"- **Target BPM**: {bp.recommended_pacing.get('bpm') or 'freeform'}",
            f"- **Dominant Framing**: {bp.recommended_visual_system.get('dominant_shot_scale')} (subject zone: `{bp.recommended_visual_system.get('primary_person_zone')}`)",
            f"- **Lighting & Color Grade**: `{bp.recommended_visual_system.get('lighting_style')}` / `{bp.recommended_visual_system.get('color_temp')}`",
            f"- **Palette Tokens**: {', '.join(f'`{c}`' for c in bp.recommended_visual_system.get('palette', []))}",
            f"- **Caption Safe Zone**: `{bp.recommended_visual_system.get('caption_safe_zone')}`",
            "",
            "## 2. Constants (Copy These Mechanics)",
            *[f"- {c}" for c in bp.formula_constants],
            "",
            "## 3. Variables (Swap For Your Promotion)",
            *[f"- {v}" for v in bp.formula_variables],
            "",
            "## 4. Cross-Platform Signals",
        ]
        for plat, items in bp.cross_platform_insights.items():
            lines.append(f"### {plat.upper()}")
            lines.extend([f"- {x}" for x in items] or ["- No items captured."])
            lines.append("")
        return "\n".join(lines) + "\n"

    def _render_blueprint_md(self, bp: PakuriBlueprint) -> str:
        lines = [
            f"# Promo Pakuri Blueprint: {bp.product_name}",
            "",
            f"> **Product**: {bp.product_summary}",
            f"> **Target Audience**: {bp.target_audience} | **Promo Goal**: {bp.promo_goal}",
            "",
            "## 1. Hook Lab (0-3s Shootable Variants)",
            "",
        ]
        for hv in bp.hook_variants:
            lines += [
                f"### {hv.id.upper()}: {hv.archetype} — {hv.hook_title}",
                f"- **Window**: {hv.time_window}",
                f"- **Spoken Line**: \"{hv.spoken_line}\"",
                f"- **On-Screen Text**: `{hv.on_screen_text}`",
                f"- **Visual Direction**: {hv.visual_direction}",
                f"- **Person Placement & Framing**: {hv.person_placement}",
                f"- **Camera & Motion**: {hv.camera_and_motion}",
                f"- **Color & Lighting**: {hv.color_and_lighting}",
                f"- **Audio / SFX Cue**: {hv.audio_cue}",
                f"- **Why It Works**: {hv.psychological_trigger}",
                "",
            ]

        lines += ["## 2. Shot-by-Shot Storyboard", ""]
        for beat in bp.storyboard:
            lines += [
                f"### Beat {beat.beat_number:02d} ({beat.time_range}) — `{beat.narrative_role.upper()}`",
                f"- **Framing & Person Placement**: {beat.shot_scale} | {beat.person_placement}",
                f"- **Camera**: `{beat.camera_move}` | **Color Tokens**: {', '.join(f'`{c}`' for c in beat.color_tokens)}",
                f"- **Visual Action**: {beat.visual_action}",
                f"- **Spoken Script**: \"{beat.spoken_script}\"",
                f"- **On-Screen Text**: `{beat.on_screen_text}`",
                f"- **Audio/SFX**: {beat.audio_and_sfx}",
                f"- **Editing Note**: {beat.editing_note}",
                "",
            ]

        lines += ["## 3. Platform-Specific Cut Adaptations", ""]
        for plat, guidance in bp.platform_adaptations.items():
            lines.append(f"- **{plat}**: {guidance}")
        lines.append("")
        return "\n".join(lines)

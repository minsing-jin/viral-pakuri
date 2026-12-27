"""Core Pydantic v2 data models for viral-pakuri."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field

Platform = Literal["youtube", "reddit", "x", "tiktok"]
ContentFormat = Literal["shorts", "longform", "video", "post", "thread", "all"]
Bucket = Literal["outlier", "top_performer", "both", "baseline"]



class Project(BaseModel):
    """Isolated campaign/product workspace holding research runs, trends, dissections, and blueprints."""

    project_id: str
    name: str
    product_name: str = ""
    product_summary: str = ""
    target_audience: str = "tech builders, creators, and indie founders"
    promo_goal: str = "viral awareness and product signups"
    tone_and_aesthetic: str = "sharp, authentic, high-retention visual storytelling"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ResearchBrief(BaseModel):
    """User's promotional intent and target constraints driving deep research."""

    product_name: str = Field(..., description="Product, brand, or project being promoted")
    product_summary: str = Field(..., description="What it does and why people care")
    target_audience: str = Field(default="tech builders, creators, and indie founders")
    promo_goal: str = Field(
        default="viral awareness and product signups",
        description="Awareness, launch video, conversion, community buzz, etc.",
    )
    tone_and_aesthetic: str = Field(
        default="sharp, authentic, high-retention visual storytelling",
        description="Desired vibe, pacing, or visual style",
    )
    keywords: list[str] = Field(default_factory=list, description="Optional seed keywords")
    reference_urls: list[str] = Field(default_factory=list, description="Optional seed URLs")
    platforms: list[Platform] = Field(default_factory=lambda: ["youtube", "reddit", "x", "tiktok"])
    content_format: ContentFormat = Field(default="all")
    language: str = Field(default="en", description="Primary search language (en, ko, ja, etc.)")
    region: str = Field(default="US", description="Country/region code (US, KR, JP, etc.)")
    max_results_per_platform: int = Field(default=25, ge=5, le=100)
    deep_rounds: int = Field(default=2, ge=1, le=3, description="Multi-round snowball depth")
    upload_window: Literal["week", "month", "year", "all"] = Field(default="year")


class PlannedQuery(BaseModel):
    platform: Platform
    query: str
    angle: Literal["direct_niche", "adjacent_viral", "pain_point", "aesthetic_format", "snowball"]
    rationale: str = ""
    subreddit: str | None = None
    content_format: ContentFormat = "all"


class ResearchPlan(BaseModel):
    intent_thesis: str
    audience_pains: list[str] = Field(default_factory=list)
    visual_angles: list[str] = Field(default_factory=list)
    target_subreddits: list[str] = Field(default_factory=list)
    queries: list[PlannedQuery] = Field(default_factory=list)


class OutlierMetrics(BaseModel):
    """Multi-signal statistical outlier metrics inspired by OpenOutlier, Hookami, and Viriax."""

    baseline_views: float | None = None
    baseline_likes: float | None = None
    baseline_comments: float | None = None
    baseline_sample_size: int = 0
    baseline_source: str = "cohort"

    outlier_ratio: float = 1.0
    likes_ratio: float | None = None
    comments_ratio: float | None = None
    follower_leverage: float | None = None
    views_per_day: float = 0.0
    engagement_rate: float = 0.0
    viral_score: float = 50.0
    modified_z_score: float = 0.0
    is_statistical_outlier: bool = False
    is_top_performer: bool = False
    replicability_score: float = 100.0
    replicability_flags: list[str] = Field(default_factory=list)
    bucket: Bucket = "baseline"


class ContentItem(BaseModel):
    """Unified cross-platform content item discovered on YouTube, Reddit, X, or TikTok."""

    id: str
    platform: Platform
    url: str
    title: str
    text: str = ""
    author: str = ""
    author_id: str | None = None
    author_url: str | None = None
    author_followers: int | None = None
    subreddit: str | None = None
    published_at: str | None = None
    age_days: float | None = None
    duration_s: float | None = None
    is_short: bool = False
    has_video: bool = False
    thumbnail_url: str | None = None
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    top_comments: list[str] = Field(default_factory=list)
    discovered_by_query: str = ""
    discovered_angle: str = ""
    discovered_round: int = 1
    metrics: OutlierMetrics = Field(default_factory=OutlierMetrics)
    intent_fit_score: float = 50.0
    intent_fit_reason: str = ""
    combined_rank_score: float = 0.0
    raw_extra: dict[str, Any] = Field(default_factory=dict)


class ResearchRun(BaseModel):
    run_id: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    brief: ResearchBrief
    plan: ResearchPlan
    snowball_queries: list[PlannedQuery] = Field(default_factory=list)
    items: list[ContentItem] = Field(default_factory=list)
    outliers: list[ContentItem] = Field(default_factory=list)
    top_performers: list[ContentItem] = Field(default_factory=list)
    platform_counts: dict[str, int] = Field(default_factory=dict)
    adapter_notes: list[str] = Field(default_factory=list)
    synthesis_summary: str = ""


# --- Real-Time Trend Radar Models ---


class TrendSignal(BaseModel):
    id: str
    source: Literal["google_trends", "youtube_shorts", "tiktok_trending", "hackernews"]
    title: str
    url: str
    region: str = "US"
    traffic_label: str = ""
    views: int = 0
    likes: int = 0
    comments: int = 0
    duration_s: float | None = None
    has_video: bool = False
    thumbnail_url: str | None = None
    author: str = ""
    promo_angle: str = ""


class TrendRadarRun(BaseModel):
    radar_id: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    region: str = "US"
    niche: str = ""
    product_name: str | None = None
    signals: list[TrendSignal] = Field(default_factory=list)
    source_counts: dict[str, int] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)


# --- Video Dissection Models ---


class ColorSwatch(BaseModel):
    hex: str
    share: float
    rgb: list[int] = Field(default_factory=list)


class PersonBox(BaseModel):
    bbox: list[float]
    kind: Literal["face", "person"]
    center_x: float
    center_y: float
    area_ratio: float
    zone: str


class FramingMetrics(BaseModel):
    person_count: int = 0
    face_count: int = 0
    shot_scale: str = "B-roll / Graphic"
    primary_zone: str = "none"
    rule_of_thirds_score: float = 0.0
    headroom_pct: float | None = None
    subject_area_pct: float = 0.0
    negative_space_top_pct: float = 0.0
    negative_space_bottom_pct: float = 0.0
    caption_safe_zone: str = "bottom-third"
    symmetry_score: float = 0.0
    boxes: list[PersonBox] = Field(default_factory=list)


class CameraMotionMetrics(BaseModel):
    move: str = "static"
    pan_x: float = 0.0
    pan_y: float = 0.0
    zoom_rate: float = 0.0
    motion_energy: float = 0.0
    shake_score: float = 0.0


class ShotLookMetrics(BaseModel):
    luma_mean: float = 0.0
    luma_p95: float = 0.0
    contrast: float = 0.0
    saturation: float = 0.0
    color_temp_k: int = 5600
    color_temp_label: str = "neutral"
    lighting_style: str = "balanced"
    palette: list[ColorSwatch] = Field(default_factory=list)


class ShotAnalysis(BaseModel):
    shot_number: int
    start_s: float
    end_s: float
    duration_s: float
    start_frame: int = 0
    end_frame: int = 0
    transition_in: str = "cut"
    on_beat: bool = False
    keyframe_path: str | None = None
    framing: FramingMetrics = Field(default_factory=FramingMetrics)
    camera: CameraMotionMetrics = Field(default_factory=CameraMotionMetrics)
    look: ShotLookMetrics = Field(default_factory=ShotLookMetrics)
    on_screen_text: list[str] = Field(default_factory=list)
    transcript_segment: str = ""
    seen_summary: str = ""
    narrative_role: str = ""
    visual_hook_device: str = ""
    made_method: str = "live_action"
    made_confidence: float = 0.7


class HookBreakdown(BaseModel):
    window_s: float = 3.0
    hook_cuts: int = 0
    first_cut_s: float | None = None
    archetype: str = "Visual Pattern Interrupt"
    visual_event_0_3s: str = ""
    audio_line_0_3s: str = ""
    visual_audio_delta: str = ""
    scroll_stop_mechanism: str = ""
    hook_sheet_path: str | None = None


class VideoDissection(BaseModel):
    slug: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    source_url: str | None = None
    source_file: str
    title: str
    platform: str = "unknown"
    duration_s: float
    width: int
    height: int
    fps: float
    aspect: str
    has_audio: bool = True

    shot_count: int = 0
    cuts_per_minute: float = 0.0
    avg_shot_length_s: float = 0.0
    median_shot_length_s: float = 0.0
    bpm: float | None = None
    cut_on_beat_ratio: float = 0.0
    dominant_palette: list[ColorSwatch] = Field(default_factory=list)
    brightness_curve: dict[str, Any] = Field(default_factory=dict)
    dominant_shot_scale: str = ""
    dominant_lighting: str = ""
    dominant_color_temp: str = "neutral"
    inferred_edit_rules: list[dict[str, Any]] = Field(default_factory=list)

    hook: HookBreakdown = Field(default_factory=HookBreakdown)
    shots: list[ShotAnalysis] = Field(default_factory=list)
    transcript: str = ""
    transcript_segments: list[dict[str, Any]] = Field(default_factory=list)

    one_line_format: str = ""
    narrative_arc: list[dict[str, str]] = Field(default_factory=list)
    visual_grammar_notes: list[str] = Field(default_factory=list)
    pakuri_constants: list[str] = Field(default_factory=list)
    pakuri_variables: list[str] = Field(default_factory=list)

    package_dir: str = ""
    videomd_valid: bool = False
    videomd_errors: list[str] = Field(default_factory=list)
    timeline_sheet_path: str | None = None
    editast_json_path: str | None = None
    fcpxml_path: str | None = None
    rea_video_used: bool = False
    rea_vlm_used: bool = False
    rea_verdict: str = ""
    rea_confidence: float = 0.0
    rea_production_plan: str = ""
    rea_production_mix: list[dict[str, Any]] = Field(default_factory=list)
    rea_report_path: str | None = None
    sandbox_used: str = "local"


# --- Hook Lab & Pakuri Promo Blueprint Models ---



class ReferenceSummary(BaseModel):
    slug: str
    title: str
    platform: str = "youtube"
    duration_s: float = 0.0
    cuts_per_minute: float = 0.0
    hook_archetype: str = ""
    dominant_shot_scale: str = ""
    lighting: str = ""
    palette: list[str] = Field(default_factory=list)
    key_strength: str = ""


class HookVariant(BaseModel):
    id: str
    archetype: str
    hook_title: str
    time_window: str = "0.0s - 3.0s"
    spoken_line: str
    on_screen_text: str
    visual_direction: str
    person_placement: str
    camera_and_motion: str
    color_and_lighting: str
    audio_cue: str
    psychological_trigger: str
    inspired_by: str = ""
    source_slug: str = ""
    source_shot: int = 1
    borrowed_element: str = ""


class StoryboardBeat(BaseModel):
    beat_number: int
    time_range: str
    duration_s: float
    narrative_role: str
    shot_scale: str
    person_placement: str
    camera_move: str
    visual_action: str
    spoken_script: str
    on_screen_text: str
    color_tokens: list[str] = Field(default_factory=list)
    audio_and_sfx: str = ""
    editing_note: str = ""
    source_slug: str = ""
    source_shot: int = 1
    borrowed_element: str = ""
    image_prompt: str = ""
    generated_image_path: str | None = None


class BestCaseEntry(BaseModel):
    """Verified iconic launch/promotional reference video with creative & marketing teardown."""

    id: str
    brand: str
    title: str
    url: str
    video_id: str
    thumbnail_url: str
    archetype: Literal["kinetic_ui", "founder_problem", "cinematic_story", "product_demo", "contrarian_viral"]
    evidence: str
    hook_mechanic: str
    visual_signature: str
    why_it_worked: str
    best_for: str
    launch_tactic: str


class ChannelPlay(BaseModel):
    channel: str  # X | YouTube Shorts | Reddit | Product Hunt / HN
    format_spec: str
    post_copy: str
    distribution_tactic: str
    kpi_target: str


class RolloutStep(BaseModel):
    day: str  # D-3 | D-Day | D+2 | D+7
    action: str
    asset: str


class LaunchStrategy(BaseModel):
    """Actionable launch & promotional marketing strategy tied directly to the storyboard."""

    positioning_angle: str = ""
    target_enemy: str = ""
    hook_test_protocol: str = ""
    channel_plays: list[ChannelPlay] = Field(default_factory=list)
    rollout_plan: list[RolloutStep] = Field(default_factory=list)


class PakuriBlueprint(BaseModel):
    blueprint_id: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    product_name: str
    product_summary: str
    target_audience: str
    promo_goal: str
    source_run_id: str | None = None
    source_dissections: list[str] = Field(default_factory=list)
    language: str = "en"
    reference_summaries: list[ReferenceSummary] = Field(default_factory=list)
    adaptation_strategy: list[str] = Field(default_factory=list)

    formula_constants: list[str] = Field(default_factory=list)
    formula_variables: list[str] = Field(default_factory=list)
    cross_platform_insights: dict[str, list[str]] = Field(default_factory=dict)
    recommended_pacing: dict[str, Any] = Field(default_factory=dict)
    recommended_visual_system: dict[str, Any] = Field(default_factory=dict)

    hook_variants: list[HookVariant] = Field(default_factory=list)
    storyboard: list[StoryboardBeat] = Field(default_factory=list)
    platform_adaptations: dict[str, str] = Field(default_factory=dict)
    launch_strategy: LaunchStrategy = Field(default_factory=LaunchStrategy)
    formula_md_path: str | None = None
    blueprint_md_path: str | None = None


class SwipePin(BaseModel):
    """Foreplay-style swiped outlier video or audience pain thread pinned to a project board."""

    pin_id: str
    kind: Literal["video", "pain_thread", "note"] = "video"
    platform: str = "youtube"
    title: str
    url: str = ""
    author: str = ""
    thumbnail_url: str | None = None
    outlier_ratio: float | None = None
    views: int = 0
    note: str = ""
    dissection_slug: str | None = None
    connected: bool = True
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ProjectBoard(BaseModel):
    """Persisted Poppy/FigJam-style Remix Canvas state for a project."""

    project_id: str
    connected_runs: list[str] = Field(default_factory=list)
    connected_dissections: list[str] = Field(default_factory=list)
    pins: list[SwipePin] = Field(default_factory=list)

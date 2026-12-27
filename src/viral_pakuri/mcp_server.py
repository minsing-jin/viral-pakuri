"""MCP server exposing project-scoped viral-pakuri tools to any MCP-compatible agent."""

from __future__ import annotations

from typing import Any, Literal

try:
    from mcp.server.mcpserver import MCPServer as _MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as _MCPServer  # type: ignore[no-redef]

from viral_pakuri.best_cases import get_best_cases
from viral_pakuri.dissector import VideoDissector
from viral_pakuri.rea_module import ReaVideoModule
from viral_pakuri.models import ResearchBrief, SwipePin
from viral_pakuri.research import DeepResearchEngine
from viral_pakuri.storage import DEFAULT_PROJECT_ID, WorkspaceStore, make_id
from viral_pakuri.synthesizer import PakuriSynthesizer
from viral_pakuri.trends import TrendRadarEngine

mcp = _MCPServer(
    "viral-pakuri",
    instructions=(
        "Project-scoped viral content deep research (YouTube, Reddit, X, TikTok), live Trend Radar, "
        "statistical outlier detection, Docker-sandboxed shot-by-shot visual/framing/color video dissection "
        "(official VIDEO.md + editast + timeline.json), and promotional Hook/Pakuri blueprint synthesis."
    ),
)


@mcp.tool()
def manage_projects(
    action: Literal["list", "create", "get", "delete"] = "list",
    project_id: str | None = None,
    name: str | None = None,
    product_name: str = "",
    product_summary: str = "",
    target_audience: str = "tech builders, creators, and indie founders",
    promo_goal: str = "viral awareness and product signups",
) -> dict[str, Any]:
    """Create, list, inspect, or delete isolated campaign/product projects."""
    store = WorkspaceStore()
    if action == "list":
        return {"projects": store.list_projects()}
    if action == "create":
        if not name:
            return {"error": "Provide `name` when creating a project."}
        proj = store.create_project(
            name=name,
            product_name=product_name or name,
            product_summary=product_summary,
            target_audience=target_audience,
            promo_goal=promo_goal,
            project_id=project_id,
        )
        return {"created": proj.model_dump()}
    if action == "get":
        return {"project": store.get_project(project_id or DEFAULT_PROJECT_ID).model_dump()}
    if action == "delete":
        if not project_id:
            return {"error": "Provide `project_id` to delete."}
        store.delete_project(project_id)
        return {"deleted": project_id}
    return {"error": f"Unknown action: {action}"}


@mcp.tool()
async def deep_research(
    product_name: str,
    product_summary: str,
    project_id: str = DEFAULT_PROJECT_ID,
    target_audience: str = "tech builders, creators, and indie founders",
    promo_goal: str = "viral awareness and product signups",
    tone_and_aesthetic: str = "sharp, authentic, high-retention visual storytelling",
    platforms: list[Literal["youtube", "reddit", "x", "tiktok"]] | None = None,
    keywords: list[str] | None = None,
    reference_urls: list[str] | None = None,
    content_format: Literal["shorts", "longform", "video", "post", "thread", "all"] = "all",
    upload_window: Literal["week", "month", "year", "all"] = "year",
    deep_rounds: int = 2,
    max_results_per_platform: int = 20,
) -> dict[str, Any]:
    """Run a user-tailored multi-round deep research sweep inside a project across YouTube, Reddit, X, and TikTok."""
    store = WorkspaceStore(project_id=project_id)
    brief = ResearchBrief(
        product_name=product_name,
        product_summary=product_summary,
        target_audience=target_audience,
        promo_goal=promo_goal,
        tone_and_aesthetic=tone_and_aesthetic,
        platforms=platforms or ["youtube", "reddit", "x", "tiktok"],
        keywords=keywords or [],
        reference_urls=reference_urls or [],
        content_format=content_format,
        upload_window=upload_window,
        deep_rounds=max(1, min(3, deep_rounds)),
        max_results_per_platform=max(5, min(60, max_results_per_platform)),
    )
    engine = DeepResearchEngine(store=store)
    run = await engine.run(brief)
    return {
        "project_id": store.project_id,
        "run_id": run.run_id,
        "intent_thesis": run.plan.intent_thesis,
        "audience_pains": run.plan.audience_pains,
        "visual_angles": run.plan.visual_angles,
        "platform_counts": run.platform_counts,
        "adapter_notes": run.adapter_notes,
        "synthesis_summary": run.synthesis_summary,
        "top_outliers": [
            {
                "id": it.id,
                "platform": it.platform,
                "title": it.title,
                "author": it.author,
                "url": it.url,
                "views": it.views,
                "has_video": it.has_video,
                "outlier_ratio": it.metrics.outlier_ratio,
                "viral_score": it.metrics.viral_score,
                "modified_z_score": it.metrics.modified_z_score,
                "follower_leverage": it.metrics.follower_leverage,
                "intent_fit_score": it.intent_fit_score,
                "intent_fit_reason": it.intent_fit_reason,
                "baseline_source": it.metrics.baseline_source,
            }
            for it in run.outliers[:12]
        ],
        "top_performers": [
            {
                "id": it.id,
                "platform": it.platform,
                "title": it.title,
                "author": it.author,
                "url": it.url,
                "views": it.views,
                "has_video": it.has_video,
                "outlier_ratio": it.metrics.outlier_ratio,
                "intent_fit_score": it.intent_fit_score,
            }
            for it in run.top_performers[:10]
        ],
    }


@mcp.tool()
async def trend_radar(
    region: str = "US",
    niche: str = "",
    project_id: str = DEFAULT_PROJECT_ID,
    product_name: str | None = None,
    product_summary: str | None = None,
) -> dict[str, Any]:
    """Scan live viral trends across YouTube Shorts (7d), TikTok Trending, Google Trends RSS, and Hacker News."""
    engine = TrendRadarEngine(store=WorkspaceStore(project_id=project_id))
    res = await engine.run(
        region=region,
        niche=niche,
        product_name=product_name,
        product_summary=product_summary,
    )
    return {"project_id": project_id, **res.model_dump()}


@mcp.tool()
async def dissect_video(
    source: str,
    project_id: str = DEFAULT_PROJECT_ID,
    title: str | None = None,
    skip_vlm: bool = False,
    sandbox_mode: Literal["auto", "docker", "local"] = "auto",
) -> dict[str, Any]:
    """Dissect any video URL or local video file inside a project into VIDEO.md + editast + timeline.json."""
    store = WorkspaceStore(project_id=project_id)
    dissector = VideoDissector(store=store)
    res = await dissector.dissect(
        source=source,
        title_override=title,
        skip_vlm=skip_vlm,
        sandbox_mode=sandbox_mode,
    )
    return {
        "project_id": store.project_id,
        "slug": res.slug,
        "title": res.title,
        "platform": res.platform,
        "sandbox_used": res.sandbox_used,
        "duration_s": res.duration_s,
        "aspect": res.aspect,
        "shot_count": res.shot_count,
        "cuts_per_minute": res.cuts_per_minute,
        "avg_shot_length_s": res.avg_shot_length_s,
        "bpm": res.bpm,
        "dominant_shot_scale": res.dominant_shot_scale,
        "dominant_lighting": res.dominant_lighting,
        "dominant_color_temp": res.dominant_color_temp,
        "dominant_palette": [c.model_dump() for c in res.dominant_palette],
        "hook": res.hook.model_dump(),
        "one_line_format": res.one_line_format,
        "visual_grammar_notes": res.visual_grammar_notes,
        "pakuri_constants": res.pakuri_constants,
        "pakuri_variables": res.pakuri_variables,
        "videomd_valid": res.videomd_valid,
        "videomd_errors": res.videomd_errors,
        "package_dir": res.package_dir,
    }


@mcp.tool()
async def batch_dissect(
    sources: list[str],
    project_id: str = DEFAULT_PROJECT_ID,
    skip_vlm: bool = False,
    sandbox_mode: Literal["auto", "docker", "local"] = "auto",
) -> dict[str, Any]:
    """Ingest and dissect multiple video URLs/files (up to 10) inside a project's isolated sandbox."""
    store = WorkspaceStore(project_id=project_id)
    dissector = VideoDissector(store=store)
    succeeded: list[dict[str, Any]] = []
    failed: list[dict[str, str]] = []
    for src in sources[:10]:
        src_clean = src.strip()
        if not src_clean:
            continue
        try:
            res = await dissector.dissect(
                source=src_clean, skip_vlm=skip_vlm, sandbox_mode=sandbox_mode
            )
            succeeded.append(
                {
                    "slug": res.slug,
                    "title": res.title,
                    "duration_s": res.duration_s,
                    "shot_count": res.shot_count,
                    "cuts_per_minute": res.cuts_per_minute,
                    "sandbox_used": res.sandbox_used,
                    "videomd_valid": res.videomd_valid,
                }
            )
        except Exception as exc:
            failed.append({"source": src_clean, "error": str(exc)})
    return {"project_id": store.project_id, "succeeded": succeeded, "failed": failed}


@mcp.tool()
def read_videomd_layer(
    slug: str,
    layer: Literal["VIDEO.md", "timeline", "content", "look", "sound", "pakuri", "shot"] = "VIDEO.md",
    shot_number: int | None = None,
    project_id: str = DEFAULT_PROJECT_ID,
) -> str:
    """Progressively read a specific layer of a dissected video's `VIDEO.md` package."""
    store = WorkspaceStore(project_id=project_id)
    pkg = store.dissections_dir / slug
    if not pkg.exists():
        return f"Dissection '{slug}' not found in project '{store.project_id}'."
    mapping = {
        "VIDEO.md": pkg / "VIDEO.md",
        "timeline": pkg / "video" / "timeline.md",
        "content": pkg / "video" / "content.md",
        "look": pkg / "video" / "look.md",
        "sound": pkg / "video" / "sound.md",
        "pakuri": pkg / "video" / "x-pakuri.md",
    }
    if layer == "shot":
        if shot_number is None:
            return "Specify `shot_number` (1-indexed) when layer='shot'."
        matches = sorted((pkg / "video" / "shots").glob(f"*{shot_number}.md"))
        target = pkg / "video" / "shots" / f"{shot_number:02d}.md"
        if not target.exists() and matches:
            target = matches[0]
    else:
        target = mapping[layer]

    if not target.exists():
        return f"Layer file not found: {target.name}"
    return target.read_text(encoding="utf-8")


@mcp.tool()
async def generate_hooks(
    product_name: str,
    product_summary: str,
    project_id: str = DEFAULT_PROJECT_ID,
    target_audience: str = "tech builders and creators",
    promo_goal: str = "viral awareness and signups",
    research_run_id: str | None = None,
    dissection_slugs: list[str] | None = None,
    count: int = 6,
) -> dict[str, Any]:
    """Generate shootable 0-3s promotional hook variants grounded in project research & dissections."""
    store = WorkspaceStore(project_id=project_id)
    run = store.load_research(research_run_id) if research_run_id else None
    dissections = [store.load_dissection(s) for s in (dissection_slugs or [])]
    synth = PakuriSynthesizer(store=store)
    hooks = await synth.generate_hooks_only(
        product_name=product_name,
        product_summary=product_summary,
        target_audience=target_audience,
        promo_goal=promo_goal,
        research_run=run,
        dissections=dissections,
        count=max(2, min(10, count)),
    )
    return {
        "project_id": store.project_id,
        "product_name": product_name,
        "hook_variants": [h.model_dump() for h in hooks],
    }


@mcp.tool()
async def build_pakuri_blueprint(
    product_name: str,
    product_summary: str,
    project_id: str = DEFAULT_PROJECT_ID,
    target_audience: str = "tech builders and creators",
    promo_goal: str = "viral awareness and product signups",
    research_run_id: str | None = None,
    dissection_slugs: list[str] | None = None,
) -> dict[str, Any]:
    """Synthesize a complete end-to-end promotional Pakuri Blueprint inside a project."""
    store = WorkspaceStore(project_id=project_id)
    run = store.load_research(research_run_id) if research_run_id else None
    dissections = [store.load_dissection(s) for s in (dissection_slugs or [])]
    synth = PakuriSynthesizer(store=store)
    bp = await synth.synthesize_blueprint(
        product_name=product_name,
        product_summary=product_summary,
        target_audience=target_audience,
        promo_goal=promo_goal,
        research_run=run,
        dissections=dissections,
    )
    return {"project_id": store.project_id, **bp.model_dump()}








@mcp.tool()
async def run_rea_video(
    slug: str,
    use_vlm: bool = False,
    lang: str = "en",
    max_vlm_shots: int = 4,
    project_id: str = DEFAULT_PROJECT_ID,
) -> dict[str, Any]:
    """Run the optional `rea-video` module on a dissected video to classify every shot
    (live_action / ai_video / cg_3d / code_render / still_motion), build a production plan,
    and generate an interactive `rea_raw/report.html` (auto-bridges OpenRouter Neon when use_vlm=True).
    """
    store = WorkspaceStore(project_id=project_id)
    dis = store.load_dissection(slug)
    mod = ReaVideoModule()
    enriched = await mod.enrich_dissection(
        dis,
        package_dir=store.dissection_dir(slug),
        use_vlm=use_vlm,
        lang=lang,
        max_vlm_shots=max_vlm_shots,
    )
    store.save_dissection(enriched)
    return {
        "slug": enriched.slug,
        "rea_video_used": enriched.rea_video_used,
        "rea_vlm_used": enriched.rea_vlm_used,
        "verdict": enriched.rea_verdict,
        "confidence": enriched.rea_confidence,
        "production_plan": enriched.rea_production_plan,
        "production_mix": enriched.rea_production_mix,
        "report_path": enriched.rea_report_path,
    }


@mcp.tool()
def list_best_cases(
    archetype: Literal["all", "kinetic_ui", "founder_problem", "cinematic_story", "product_demo", "contrarian_viral"] = "all",
) -> dict[str, Any]:
    """Return curated Hall-of-Fame product launch & promotional video best cases (verified YouTube URLs + hook/visual/launch teardowns) ready for dissect_video."""
    cases = get_best_cases(None if archetype == "all" else archetype)
    return {"count": len(cases), "best_cases": [c.model_dump() for c in cases]}


@mcp.tool()
def manage_board(
    action: Literal["get", "pin", "unpin", "set_connections"] = "get",
    project_id: str = DEFAULT_PROJECT_ID,
    title: str = "",
    url: str = "",
    platform: str = "note",
    pin_id: str | None = None,
    connected_dissections: list[str] | None = None,
    connected_runs: list[str] | None = None,
) -> dict[str, Any]:
    """Inspect or update a project's Remix Board (pin references/notes or toggle connected dissections & research runs)."""
    store = WorkspaceStore(project_id=project_id)
    if action == "get":
        return store.load_board().model_dump()
    if action == "pin":
        if not title:
            return {"error": "Provide `title` to pin."}
        pin = SwipePin(pin_id=make_id("pin", title[:20]), kind="note" if not url else "video", platform=platform, title=title, url=url)
        return store.add_pin(pin).model_dump()
    if action == "unpin":
        if not pin_id:
            return {"error": "Provide `pin_id` to unpin."}
        return store.remove_pin(pin_id).model_dump()
    if action == "set_connections":
        b = store.load_board()
        if connected_dissections is not None:
            b.connected_dissections = connected_dissections
        if connected_runs is not None:
            b.connected_runs = connected_runs
        store.save_board(b)
        return b.model_dump()
    return {"error": f"Unknown action: {action}"}


@mcp.tool()
def list_workspace_artifacts(project_id: str = DEFAULT_PROJECT_ID) -> dict[str, Any]:
    """List projects and saved research runs, trend radars, video dissections, and blueprints in a project."""
    store = WorkspaceStore(project_id=project_id)
    return {
        "project": store.get_project().model_dump(),
        "projects": store.list_projects(),
        "workspace": str(store.root),
        "research_runs": store.list_research(),
        "trends": store.list_trends(),
        "dissections": store.list_dissections(),
        "blueprints": store.list_blueprints(),
    }


def main(transport: str = "stdio", host: str = "127.0.0.1", port: int = 8766) -> None:
    if transport == "streamable-http":
        if hasattr(mcp, "settings"):
            mcp.settings.host = host
            mcp.settings.port = port
        mcp.run(transport="streamable-http")
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

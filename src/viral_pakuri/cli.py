"""Rich CLI for viral-pakuri: deep research, Trend Radar, sandboxed video dissection, Hook Lab, MCP, and Web Studio."""

from __future__ import annotations

import asyncio
import json
from typing import Optional

import typer
import uvicorn
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from viral_pakuri.dissector import VideoDissector
from viral_pakuri.models import ResearchBrief
from viral_pakuri.research import DeepResearchEngine
from viral_pakuri.sandbox import SandboxRunner
from viral_pakuri.storage import WorkspaceStore
from viral_pakuri.synthesizer import PakuriSynthesizer
from viral_pakuri.trends import TrendRadarEngine

app = typer.Typer(
    name="viral-pakuri",
    help="Deep viral research, live Trend Radar, outlier detection, sandboxed video dissection, and Hook/Pakuri Blueprint generator.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def research(
    product: str = typer.Option(..., "--product", "-p", help="Product or project name"),
    summary: str = typer.Option(..., "--summary", "-s", help="What it does and why people care"),
    audience: str = typer.Option("tech builders, creators, and indie founders", "--audience", "-a"),
    goal: str = typer.Option("viral awareness and product signups", "--goal", "-g"),
    aesthetic: str = typer.Option("sharp, authentic, high-retention visual storytelling", "--aesthetic"),
    platforms: str = typer.Option(
        "youtube,reddit,x,tiktok", "--platforms", help="Comma-separated: youtube,reddit,x,tiktok"
    ),
    keywords: Optional[str] = typer.Option(None, "--keywords", "-k", help="Comma-separated seed keywords"),
    refs: Optional[str] = typer.Option(None, "--refs", help="Comma-separated seed reference URLs"),
    format_: str = typer.Option("all", "--format", help="shorts|longform|video|post|all"),
    window: str = typer.Option("year", "--window", help="week|month|year|all"),
    rounds: int = typer.Option(2, "--rounds", min=1, max=3),
    limit: int = typer.Option(20, "--limit", min=5, max=60),
    json_out: bool = typer.Option(False, "--json", help="Print raw JSON result"),
) -> None:
    """Run multi-round deep research across YouTube, Reddit, X, and TikTok."""
    plats = [
        p.strip()
        for p in platforms.split(",")
        if p.strip() in ("youtube", "reddit", "x", "tiktok")
    ]
    kws = [k.strip() for k in (keywords or "").split(",") if k.strip()]
    ref_urls = [u.strip() for u in (refs or "").split(",") if u.strip()]
    brief = ResearchBrief(
        product_name=product,
        product_summary=summary,
        target_audience=audience,
        promo_goal=goal,
        tone_and_aesthetic=aesthetic,
        platforms=plats or ["youtube", "reddit", "x", "tiktok"],  # type: ignore[arg-type]
        keywords=kws,
        reference_urls=ref_urls,
        content_format=format_,  # type: ignore[arg-type]
        upload_window=window,  # type: ignore[arg-type]
        deep_rounds=rounds,
        max_results_per_platform=limit,
    )
    engine = DeepResearchEngine()
    with console.status(f"[bold cyan]Running {rounds}-round deep research across {brief.platforms}..."):
        run = asyncio.run(engine.run(brief))

    if json_out:
        console.print(run.model_dump_json(indent=2))
        return

    console.print(
        Panel(
            f"[bold]Run ID:[/bold] {run.run_id}\n"
            f"[bold]Intent Thesis:[/bold] {run.plan.intent_thesis}\n"
            f"[bold]Platforms:[/bold] {run.platform_counts}\n"
            f"[bold]Outliers:[/bold] {len(run.outliers)} | [bold]Top Performers:[/bold] {len(run.top_performers)}",
            title=f"Deep Research Complete — {product}",
            border_style="cyan",
        )
    )

    tbl = Table(title="Top Statistical Outliers")
    tbl.add_column("Plat", style="magenta", width=7)
    tbl.add_column("Title", max_width=46)
    tbl.add_column("Views", justify="right")
    tbl.add_column("Ratio", justify="right", style="bold green")
    tbl.add_column("Mod-Z", justify="right")
    tbl.add_column("Fit", justify="right", style="cyan")
    for it in run.outliers[:12]:
        tbl.add_row(
            it.platform,
            it.title[:46],
            f"{it.views:,}",
            f"{it.metrics.outlier_ratio:.2f}x",
            f"{it.metrics.modified_z_score:.1f}",
            f"{it.intent_fit_score:.0f}",
        )
    console.print(tbl)


@app.command()
def trends(
    region: str = typer.Option("US", "--region", "-r", help="Country code: US, KR, JP, etc."),
    niche: str = typer.Option("", "--niche", "-n", help="Optional niche keyword for Shorts & HN"),
    product: Optional[str] = typer.Option(None, "--product", "-p", help="Optional product to map promo angles"),
    summary: Optional[str] = typer.Option(None, "--summary", "-s", help="Optional product summary"),
    json_out: bool = typer.Option(False, "--json"),
) -> None:
    """Scan live viral trends across YouTube Shorts, TikTok Trending, Google Trends, and Hacker News."""
    engine = TrendRadarEngine()
    with console.status(f"[bold cyan]Scanning live Trend Radar ({region})..."):
        res = asyncio.run(
            engine.run(region=region, niche=niche, product_name=product, product_summary=summary)
        )
    if json_out:
        console.print(res.model_dump_json(indent=2))
        return
    tbl = Table(title=f"Live Trend Radar ({res.region}) — {res.source_counts}")
    tbl.add_column("Source", style="magenta", width=15)
    tbl.add_column("Title", max_width=52)
    tbl.add_column("Signal", justify="right", style="green")
    tbl.add_column("Video", width=5)
    for s in res.signals[:20]:
        tbl.add_row(s.source, s.title[:52], s.traffic_label, "YES" if s.has_video else "-")
    console.print(tbl)


@app.command()
def dissect(
    source: str = typer.Argument(..., help="Video URL (YouTube/Shorts/TikTok/Reels/X/Reddit) or local path"),
    title: Optional[str] = typer.Option(None, "--title", "-t"),
    skip_vlm: bool = typer.Option(False, "--skip-vlm", help="Run deterministic CV/editast pass only"),
    sandbox: str = typer.Option("auto", "--sandbox", help="auto | docker | local"),
    json_out: bool = typer.Option(False, "--json"),
) -> None:
    """Dissect a video into shot-by-shot framing, person placement, camera, color palette, hooks, and VIDEO.md."""
    dissector = VideoDissector()
    with console.status(f"[bold cyan]Dissecting ({sandbox} sandbox): {source}..."):
        res = asyncio.run(
            dissector.dissect(
                source=source, title_override=title, skip_vlm=skip_vlm, sandbox_mode=sandbox
            )
        )

    if json_out:
        console.print(res.model_dump_json(indent=2))
        return

    pal = " ".join(c.hex for c in res.dominant_palette[:5])
    console.print(
        Panel(
            f"[bold]Slug:[/bold] {res.slug} | [bold]Sandbox:[/bold] {res.sandbox_used}\n"
            f"[bold]Package:[/bold] {res.package_dir}\n"
            f"[bold]VIDEO.md Valid:[/bold] {'YES' if res.videomd_valid else 'NO'} {res.videomd_errors or ''}\n"
            f"[bold]Duration:[/bold] {res.duration_s}s ({res.aspect}) | [bold]Shots:[/bold] {res.shot_count} | [bold]CPM:[/bold] {res.cuts_per_minute} | [bold]BPM:[/bold] {res.bpm}\n"
            f"[bold]Framing/Light/Temp:[/bold] {res.dominant_shot_scale} / {res.dominant_lighting} / {res.dominant_color_temp}\n"
            f"[bold]Palette:[/bold] {pal}\n"
            f"[bold]Hook (0-3s):[/bold] {res.hook.archetype} — {res.hook.visual_event_0_3s}",
            title=f"Video Dissected — {res.title[:50]}",
            border_style="green" if res.videomd_valid else "yellow",
        )
    )


@app.command("sandbox-build")
def sandbox_build() -> None:
    """Build the isolated Docker sandbox worker image (`viral-pakuri-sandbox:latest`)."""
    runner = SandboxRunner()
    with console.status(f"[bold cyan]Building Docker sandbox image `{runner.image}`..."):
        ok, out = runner.build_image()
    if ok:
        console.print(f"[bold green]Sandbox image ready: {runner.image}[/bold green]")
    else:
        console.print(f"[bold red]Sandbox build failed:[/bold red]\n{out}")
        raise typer.Exit(1)


@app.command()
def hooks(
    product: str = typer.Option(..., "--product", "-p"),
    summary: str = typer.Option(..., "--summary", "-s"),
    audience: str = typer.Option("tech builders and creators", "--audience", "-a"),
    goal: str = typer.Option("viral awareness and signups", "--goal", "-g"),
    run_id: Optional[str] = typer.Option(None, "--run-id"),
    dissections: Optional[str] = typer.Option(None, "--dissections", help="Comma-separated dissection slugs"),
    count: int = typer.Option(6, "--count", min=2, max=10),
    json_out: bool = typer.Option(False, "--json"),
) -> None:
    """Generate shootable 0-3s promotional hook variants grounded in research & dissected videos."""
    store = WorkspaceStore()
    run = store.load_research(run_id) if run_id else None
    slugs = [s.strip() for s in (dissections or "").split(",") if s.strip()]
    dis_objs = [store.load_dissection(s) for s in slugs]
    synth = PakuriSynthesizer(store=store)
    with console.status("[bold cyan]Synthesizing tailored 0-3s Hook Variants..."):
        variants = asyncio.run(
            synth.generate_hooks_only(
                product_name=product,
                product_summary=summary,
                target_audience=audience,
                promo_goal=goal,
                research_run=run,
                dissections=dis_objs,
                count=count,
            )
        )
    if json_out:
        console.print(json.dumps([v.model_dump() for v in variants], indent=2, ensure_ascii=False))
        return
    for hv in variants:
        console.print(
            Panel(
                f"[bold]Spoken:[/bold] \"{hv.spoken_line}\"\n"
                f"[bold]Text:[/bold] {hv.on_screen_text}\n"
                f"[bold]Visual:[/bold] {hv.visual_direction}\n"
                f"[bold]Person Placement:[/bold] {hv.person_placement}\n"
                f"[bold]Camera:[/bold] {hv.camera_and_motion} | [bold]Color/Light:[/bold] {hv.color_and_lighting}\n"
                f"[bold]Audio:[/bold] {hv.audio_cue}",
                title=f"{hv.id.upper()} · {hv.archetype}",
                border_style="magenta",
            )
        )


@app.command()
def pakuri(
    product: str = typer.Option(..., "--product", "-p"),
    summary: str = typer.Option(..., "--summary", "-s"),
    audience: str = typer.Option("tech builders and creators", "--audience", "-a"),
    goal: str = typer.Option("viral awareness and signups", "--goal", "-g"),
    run_id: Optional[str] = typer.Option(None, "--run-id"),
    dissections: Optional[str] = typer.Option(None, "--dissections", help="Comma-separated dissection slugs"),
    json_out: bool = typer.Option(False, "--json"),
) -> None:
    """Synthesize a complete formula.md + promo-blueprint.md with hooks and shot-by-shot storyboard."""
    store = WorkspaceStore()
    run = store.load_research(run_id) if run_id else None
    slugs = [s.strip() for s in (dissections or "").split(",") if s.strip()]
    dis_objs = [store.load_dissection(s) for s in slugs]
    synth = PakuriSynthesizer(store=store)
    with console.status("[bold cyan]Synthesizing full Pakuri Promotion Blueprint..."):
        bp = asyncio.run(
            synth.synthesize_blueprint(
                product_name=product,
                product_summary=summary,
                target_audience=audience,
                promo_goal=goal,
                research_run=run,
                dissections=dis_objs,
            )
        )
    if json_out:
        console.print(bp.model_dump_json(indent=2))
        return
    console.print(
        Panel(
            f"[bold]Blueprint ID:[/bold] {bp.blueprint_id}\n"
            f"[bold]formula.md:[/bold] {bp.formula_md_path}\n"
            f"[bold]promo-blueprint.md:[/bold] {bp.blueprint_md_path}\n"
            f"[bold]Hooks:[/bold] {len(bp.hook_variants)} | [bold]Beats:[/bold] {len(bp.storyboard)}",
            title=f"Pakuri Blueprint Ready — {product}",
            border_style="green",
        )
    )


@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", "--host"),
    port: int = typer.Option(8765, "--port"),
) -> None:
    """Launch the Viral Pakuri Web Dissection Studio & Hook Builder."""
    console.print(f"[bold green]Launching Viral Pakuri Web Studio at http://{host}:{port}[/bold green]")
    uvicorn.run("viral_pakuri.web_app:app", host=host, port=port, reload=False)


@app.command("mcp")
def run_mcp(
    transport: str = typer.Option("stdio", "--transport", help="stdio | streamable-http"),
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8766, "--port"),
) -> None:
    """Start the viral-pakuri MCP server (stdio or streamable-http)."""
    from viral_pakuri.mcp_server import main as mcp_main

    mcp_main(transport=transport, host=host, port=port)


@app.command("runs")
def list_runs() -> None:
    """List saved research runs, trend radars, video dissections, and blueprints."""
    store = WorkspaceStore()
    console.print(f"[bold]Workspace:[/bold] {store.root}")
    console.print(f"Research runs: {len(store.list_research())}")
    for r in store.list_research()[:8]:
        console.print(f"  - {r['run_id']} ({r['product_name']}: {r['total_items']} items, {r['outliers']} outliers)")
    console.print(f"Trend radars: {len(store.list_trends())}")
    for tr in store.list_trends()[:8]:
        console.print(f"  - {tr['radar_id']} ({tr['region']}: {tr['signal_count']} signals)")
    console.print(f"Dissections: {len(store.list_dissections())}")
    for d in store.list_dissections()[:8]:
        console.print(f"  - {d['slug']} ({d['duration_s']}s, {d['shot_count']} shots, videomd={d['videomd_valid']})")
    console.print(f"Blueprints: {len(store.list_blueprints())}")
    for b in store.list_blueprints()[:8]:
        console.print(f"  - {b['blueprint_id']} ({b['product_name']}: {b['hook_count']} hooks)")


if __name__ == "__main__":
    app()

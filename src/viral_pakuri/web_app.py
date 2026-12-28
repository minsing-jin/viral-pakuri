"""FastAPI backend for the Viral Pakuri Project-Scoped Web Studio, Trend Radar & Hook Builder."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, AsyncGenerator, Literal

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
import html as _html
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from viral_pakuri import __version__
from viral_pakuri.best_cases import get_best_cases
from viral_pakuri.config import get_settings
from viral_pakuri.dissector import VideoDissector
from viral_pakuri.rea_module import ReaVideoModule
from viral_pakuri.intake import DirectorIntakeEngine, IntakeChatRequest
from viral_pakuri.models import ProjectBoard, ResearchBrief, SwipePin
from viral_pakuri.research import DeepResearchEngine
from viral_pakuri.sandbox import SandboxRunner
from viral_pakuri.storage import DEFAULT_PROJECT_ID, WorkspaceStore, make_id, slugify
from viral_pakuri.synthesizer import PakuriSynthesizer
from viral_pakuri.trends import TrendRadarEngine

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="viral-pakuri Web Studio",
    version=__version__,
    description="Project-scoped deep viral research, live Trend Radar, outlier detection, sandboxed video dissection, and Hook/Pakuri Blueprint studio.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProjectCreateRequest(BaseModel):
    name: str
    product_name: str = ""
    product_summary: str = ""
    target_audience: str = "tech builders, creators, and indie founders"
    promo_goal: str = "viral awareness and product signups"
    tone_and_aesthetic: str = "sharp, authentic, high-retention visual storytelling"


class ProjectUpdateRequest(BaseModel):
    name: str | None = None
    product_name: str | None = None
    product_summary: str | None = None
    target_audience: str | None = None
    promo_goal: str | None = None
    tone_and_aesthetic: str | None = None


class DissectUrlRequest(BaseModel):
    source: str
    title: str | None = None
    skip_vlm: bool = False
    sandbox_mode: Literal["auto", "docker", "local"] | None = None


class BatchDissectRequest(BaseModel):
    sources: list[str]
    skip_vlm: bool = False
    sandbox_mode: Literal["auto", "docker", "local"] | None = None


class TrendRadarRequest(BaseModel):
    region: str = "US"
    niche: str = ""
    product_name: str | None = None
    product_summary: str | None = None


class HookLabRequest(BaseModel):
    product_name: str
    product_summary: str
    target_audience: str = "tech builders, creators, and indie founders"
    promo_goal: str = "viral awareness and product signups"
    tone: str = "sharp, authentic, high-retention"
    research_run_id: str | None = None
    dissection_slugs: list[str] = Field(default_factory=list)
    count: int = Field(default=6, ge=2, le=10)
    language: str = "en"


class BlueprintRequest(BaseModel):
    product_name: str
    product_summary: str
    target_audience: str = "tech builders, creators, and indie founders"
    promo_goal: str = "viral awareness and product signups"
    tone: str = "sharp, authentic, high-retention"
    research_run_id: str | None = None
    dissection_slugs: list[str] = Field(default_factory=list)
    language: str = "en"


class BeatImageRequest(BaseModel):
    prompt: str | None = None
    use_reference_style: bool = True


def _store(project_id: str | None = None) -> WorkspaceStore:
    return WorkspaceStore(project_id=project_id or DEFAULT_PROJECT_ID)


@app.get("/api/health")
def health() -> dict[str, Any]:
    s = get_settings()
    store = WorkspaceStore(s.resolve_workspace())
    sb = SandboxRunner(s)
    docker_ready = sb.docker_available()
    return {
        "status": "ok",
        "version": __version__,
        "workspace": str(store.base_root),
        "project_count": len(store.list_projects()),
        "llm_configured": s.has_llm(),
        "llm_provider": s.active_provider(),
        "llm_model": s.resolved_llm_model(),
        "vlm_model": s.resolved_vlm_model(),
        "image_model": s.resolved_image_model(),
        "rea_video_installed": bool(s.find_rea_video()),
        "sandbox_mode": s.sandbox_mode,
        "sandbox_docker_ready": docker_ready,
        "sandbox_active": "docker" if (s.sandbox_mode != "local" and docker_ready) else "local",
        "adapters": {
            "youtube": "data_api_v3+innertube" if s.youtube_api_key else "keyless_innertube",
            "reddit": "oauth" if s.reddit_client_id else "keyless_ddgs+oembed",
            "x": (
                "twitterapi.io"
                if s.twitterapi_io_key
                else ("official_v2" if s.x_bearer_token else "keyless_ddgs+fxtwitter")
            ),
            "tiktok": "keyless_tikwm+oembed",
        },
    }



@app.get("/api/best-cases")
def list_best_cases(archetype: str | None = Query(default=None)) -> dict[str, Any]:
    cases = get_best_cases(archetype)
    return {"best_cases": [c.model_dump() for c in cases]}


# --- Projects ---
@app.get("/api/projects")
def list_projects() -> dict[str, Any]:
    store = _store()
    return {"projects": store.list_projects()}


@app.post("/api/projects")
def create_project(req: ProjectCreateRequest) -> dict[str, Any]:
    store = _store()
    proj = store.create_project(
        name=req.name,
        product_name=req.product_name,
        product_summary=req.product_summary,
        target_audience=req.target_audience,
        promo_goal=req.promo_goal,
        tone_and_aesthetic=req.tone_and_aesthetic,
    )
    return proj.model_dump()


@app.patch("/api/projects/{project_id}")
def update_project(project_id: str, req: ProjectUpdateRequest) -> dict[str, Any]:
    store = _store()
    try:
        proj = store.update_project(project_id, **req.model_dump())
        return proj.model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: str) -> dict[str, Any]:
    store = _store()
    try:
        store.delete_project(project_id)
        return {"deleted": project_id}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")


@app.get("/api/workspace")
def list_workspace(project_id: str = Query(default=DEFAULT_PROJECT_ID)) -> dict[str, Any]:
    store = _store(project_id)
    return {
        "project": store.get_project().model_dump(),
        "projects": store.list_projects(),
        "research": store.list_research(),
        "trends": store.list_trends(),
        "dissections": store.list_dissections(),
        "blueprints": store.list_blueprints(),
        "board": store.load_board().model_dump(),
    }




class PinCreateRequest(BaseModel):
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


class BoardConnectionsRequest(BaseModel):
    connected_runs: list[str] | None = None
    connected_dissections: list[str] | None = None


@app.get("/api/board")
def get_board(project_id: str = Query(default=DEFAULT_PROJECT_ID)) -> dict[str, Any]:
    return _store(project_id).load_board().model_dump()


@app.put("/api/board")
def update_board_connections(
    req: BoardConnectionsRequest,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    board = store.load_board()
    if req.connected_runs is not None:
        board.connected_runs = req.connected_runs
    if req.connected_dissections is not None:
        board.connected_dissections = req.connected_dissections
    store.save_board(board)
    return board.model_dump()


@app.post("/api/board/pins")
def add_board_pin(
    req: PinCreateRequest,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    pin = SwipePin(
        pin_id=make_id("pin", req.title[:20]),
        kind=req.kind,
        platform=req.platform,
        title=req.title,
        url=req.url,
        author=req.author,
        thumbnail_url=req.thumbnail_url,
        outlier_ratio=req.outlier_ratio,
        views=req.views,
        note=req.note,
        dissection_slug=req.dissection_slug,
    )
    return store.add_pin(pin).model_dump()


@app.post("/api/board/pins/{pin_id}/toggle")
def toggle_board_pin(
    pin_id: str,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    return _store(project_id).toggle_pin(pin_id).model_dump()


@app.delete("/api/board/pins/{pin_id}")
def delete_board_pin(
    pin_id: str,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    return _store(project_id).remove_pin(pin_id).model_dump()




# --- Socratic Creative Director Intake Chat ---
@app.post("/api/intake/chat")
async def intake_chat(
    req: IntakeChatRequest,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    try:
        proj = store.get_project(store.project_id)
        if not req.project_name and proj:
            req.project_name = proj.product_name or proj.name
        if not req.project_summary and proj:
            req.project_summary = proj.product_summary
    except Exception:
        pass
    engine = DirectorIntakeEngine()
    res = await engine.reply(req)
    return res.model_dump()


# --- Deep Research ---
@app.post("/api/research")
async def run_research(
    brief: ResearchBrief,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    # Keep project metadata synced with the latest product brief
    try:
        store.update_project(
            store.project_id,
            product_name=brief.product_name,
            product_summary=brief.product_summary,
            target_audience=brief.target_audience,
            promo_goal=brief.promo_goal,
            tone_and_aesthetic=brief.tone_and_aesthetic,
        )
    except Exception:
        pass
    engine = DeepResearchEngine(store=store)
    run = await engine.run(brief)
    return run.model_dump()


@app.get("/api/research/{run_id}")
def get_research(
    run_id: str,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    try:
        return store.load_research(run_id).model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Research run '{run_id}' not found")


def _sse(event: str, payload: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


@app.post("/api/pipeline/stream")
async def stream_full_pipeline(
    brief: ResearchBrief,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> StreamingResponse:
    """One-click end-to-end streaming theater scoped to the active project."""

    async def gen() -> AsyncGenerator[str, None]:
        store = _store(project_id)
        try:
            store.update_project(
                store.project_id,
                product_name=brief.product_name,
                product_summary=brief.product_summary,
                target_audience=brief.target_audience,
                promo_goal=brief.promo_goal,
                tone_and_aesthetic=brief.tone_and_aesthetic,
            )
            yield _sse(
                "step",
                {
                    "stage": "research",
                    "status": "running",
                    "message": f"Hunting outliers across {', '.join(brief.platforms)}...",
                },
            )
            engine = DeepResearchEngine(store=store)
            run = await engine.run(brief)
            yield _sse(
                "step",
                {
                    "stage": "research",
                    "status": "done",
                    "run_id": run.run_id,
                    "total": len(run.items),
                    "outliers": len(run.outliers),
                    "platform_counts": run.platform_counts,
                    "message": f"Found {len(run.items)} items ({len(run.outliers)} statistical outliers).",
                },
            )

            candidates = [
                it
                for it in (run.outliers + run.top_performers + run.items)
                if it.has_video and it.url.startswith("http")
            ]
            short_cands = [it for it in candidates if (it.duration_s or 999) <= 180]
            target = (short_cands or candidates)[0] if candidates else None

            dissections = []
            if target:
                sb = SandboxRunner()
                mode = sb.resolve_mode()
                yield _sse(
                    "step",
                    {
                        "stage": "dissect",
                        "status": "running",
                        "url": target.url,
                        "title": target.title,
                        "ratio": target.metrics.outlier_ratio,
                        "sandbox": mode,
                        "message": f"Dissecting {target.metrics.outlier_ratio:.1f}x outlier in {mode} sandbox: {target.title[:60]}",
                    },
                )
                dissector = VideoDissector(store=store)
                dis = await dissector.dissect(source=target.url, title_override=target.title[:50])
                dissections.append(dis)
                yield _sse(
                    "step",
                    {
                        "stage": "dissect",
                        "status": "done",
                        "slug": dis.slug,
                        "shots": dis.shot_count,
                        "cpm": dis.cuts_per_minute,
                        "sandbox": dis.sandbox_used,
                        "message": f"Dissected {dis.shot_count} shots ({dis.cuts_per_minute} CPM, VIDEO.md valid={dis.videomd_valid}).",
                    },
                )
            else:
                yield _sse(
                    "step",
                    {
                        "stage": "dissect",
                        "status": "skipped",
                        "message": "No downloadable video URL found; synthesizing from text/thread signals.",
                    },
                )

            yield _sse(
                "step",
                {
                    "stage": "blueprint",
                    "status": "running",
                    "message": "Synthesizing 0–3s Hook Lab & Promo Blueprint...",
                },
            )
            synth = PakuriSynthesizer(store=store)
            bp = await synth.synthesize_blueprint(
                product_name=brief.product_name,
                product_summary=brief.product_summary,
                target_audience=brief.target_audience,
                promo_goal=brief.promo_goal,
                tone=brief.tone_and_aesthetic,
                research_run=run,
                dissections=dissections,
            )
            yield _sse(
                "done",
                {
                    "project_id": store.project_id,
                    "run_id": run.run_id,
                    "dissection_slug": dissections[0].slug if dissections else None,
                    "blueprint_id": bp.blueprint_id,
                    "message": "Full Pakuri pipeline complete.",
                },
            )
        except Exception as exc:
            yield _sse("error", {"message": str(exc)})

    return StreamingResponse(gen(), media_type="text/event-stream")


# --- Live Trend Radar ---
@app.post("/api/trends")
async def run_trends(
    req: TrendRadarRequest,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    engine = TrendRadarEngine(store=_store(project_id))
    res = await engine.run(
        region=req.region,
        niche=req.niche,
        product_name=req.product_name,
        product_summary=req.product_summary,
    )
    return res.model_dump()


@app.get("/api/trends/{radar_id}")
def get_trends(
    radar_id: str,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    try:
        return store.load_trend_radar(radar_id).model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Trend radar '{radar_id}' not found")


# --- Video Dissection (Single + Batch + Upload) ---
@app.post("/api/dissect")
async def dissect_url(
    req: DissectUrlRequest,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    dissector = VideoDissector(store=_store(project_id))
    try:
        res = await dissector.dissect(
            source=req.source,
            title_override=req.title,
            skip_vlm=req.skip_vlm,
            sandbox_mode=req.sandbox_mode,
        )
        return res.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/dissect/batch")
async def dissect_batch(
    req: BatchDissectRequest,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    dissector = VideoDissector(store=_store(project_id))
    succeeded: list[dict[str, Any]] = []
    failed: list[dict[str, str]] = []
    for raw in req.sources[:10]:
        src = raw.strip()
        if not src:
            continue
        try:
            res = await dissector.dissect(
                source=src,
                skip_vlm=req.skip_vlm,
                sandbox_mode=req.sandbox_mode,
            )
            succeeded.append(res.model_dump())
        except Exception as exc:
            failed.append({"source": src, "error": str(exc)})
    return {"succeeded": succeeded, "failed": failed}


@app.post("/api/dissect/upload")
async def dissect_upload(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    skip_vlm: bool = Form(default=False),
    sandbox_mode: str | None = Form(default=None),
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    filename = file.filename or "upload.mp4"
    slug = slugify(title or Path(filename).stem, max_len=40)
    pkg_dir = store.dissection_dir(slug)
    ext = Path(filename).suffix or ".mp4"
    dest = pkg_dir / f"source{ext}"
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    dissector = VideoDissector(store=store)
    try:
        res = await dissector.dissect(
            source=str(dest),
            title_override=title or Path(filename).stem,
            skip_vlm=skip_vlm,
            sandbox_mode=sandbox_mode,
        )
        return res.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/dissections/{slug}")
def get_dissection(
    slug: str,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    try:
        return store.load_dissection(slug).model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Dissection '{slug}' not found")


@app.get("/api/dissections/{slug}/layer/{layer}")
def get_videomd_layer(
    slug: str,
    layer: Literal["VIDEO.md", "timeline", "content", "look", "sound", "pakuri"],
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> PlainTextResponse:
    store = _store(project_id)
    pkg = store.dissections_dir / slug
    mapping = {
        "VIDEO.md": pkg / "VIDEO.md",
        "timeline": pkg / "video" / "timeline.md",
        "content": pkg / "video" / "content.md",
        "look": pkg / "video" / "look.md",
        "sound": pkg / "video" / "sound.md",
        "pakuri": pkg / "video" / "x-pakuri.md",
    }
    target = mapping[layer]
    if not target.exists():
        raise HTTPException(status_code=404, detail="Layer not found")
    return PlainTextResponse(target.read_text(encoding="utf-8"))




class ReaEnrichRequest(BaseModel):
    use_vlm: bool = False
    lang: str = "en"
    max_vlm_shots: int = 4


@app.post("/api/dissections/{slug}/rea")
async def run_rea_on_dissection(
    slug: str,
    req: ReaEnrichRequest = ReaEnrichRequest(),
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    try:
        dis = store.load_dissection(slug)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Dissection '{slug}' not found")
    mod = ReaVideoModule()
    if not mod.installed:
        raise HTTPException(
            status_code=400,
            detail="rea-video module is not installed on this host.",
        )
    try:
        enriched = await mod.enrich_dissection(
            dis,
            package_dir=store.dissection_dir(slug),
            use_vlm=req.use_vlm,
            lang=req.lang,
            max_vlm_shots=req.max_vlm_shots,
        )
        store.save_dissection(enriched)
        return enriched.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/dissections/{slug}/artifact/{rel_path:path}")
def get_dissection_artifact(
    slug: str,
    rel_path: str,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> FileResponse:
    store = _store(project_id)
    pkg = (store.dissections_dir / slug).resolve()
    target = (pkg / rel_path).resolve()
    if not str(target).startswith(str(pkg)) or not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Artifact not found")
    return FileResponse(target)


# --- Hook Lab & Pakuri Blueprint ---
@app.post("/api/hooks")
async def create_hooks(
    req: HookLabRequest,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    run = store.load_research(req.research_run_id) if req.research_run_id else None
    dis_objs = []
    for s in req.dissection_slugs:
        try:
            dis_objs.append(store.load_dissection(s))
        except FileNotFoundError:
            pass
    synth = PakuriSynthesizer(store=store)
    variants = await synth.generate_hooks_only(
        product_name=req.product_name,
        product_summary=req.product_summary,
        target_audience=req.target_audience,
        promo_goal=req.promo_goal,
        tone=req.tone,
        research_run=run,
        dissections=dis_objs,
        count=req.count,
        language=req.language,
    )
    return {"hook_variants": [v.model_dump() for v in variants]}


@app.post("/api/blueprints")
async def create_blueprint(
    req: BlueprintRequest,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    run = store.load_research(req.research_run_id) if req.research_run_id else None
    dis_objs = []
    for s in req.dissection_slugs:
        try:
            dis_objs.append(store.load_dissection(s))
        except FileNotFoundError:
            pass
    synth = PakuriSynthesizer(store=store)
    bp = await synth.synthesize_blueprint(
        product_name=req.product_name,
        product_summary=req.product_summary,
        target_audience=req.target_audience,
        promo_goal=req.promo_goal,
        tone=req.tone,
        research_run=run,
        dissections=dis_objs,
        language=req.language,
    )
    return bp.model_dump()


@app.get("/api/blueprints/{blueprint_id}")
def get_blueprint(
    blueprint_id: str,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    store = _store(project_id)
    try:
        return store.load_blueprint(blueprint_id).model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Blueprint not found")


@app.get("/api/blueprints/{blueprint_id}/md/{kind}")
def get_blueprint_md(
    blueprint_id: str,
    kind: Literal["formula", "blueprint"],
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> PlainTextResponse:
    store = _store(project_id)
    fname = "formula.md" if kind == "formula" else "promo-blueprint.md"
    target = store.blueprints_dir / blueprint_id / fname
    if not target.exists():
        raise HTTPException(status_code=404, detail="Markdown file not found")
    return PlainTextResponse(target.read_text(encoding="utf-8"))




@app.patch("/api/blueprints/{blueprint_id}")
def update_blueprint(
    blueprint_id: str,
    payload: dict[str, Any],
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    from viral_pakuri.models import PakuriBlueprint

    store = _store(project_id)
    try:
        current = store.load_blueprint(blueprint_id).model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Blueprint not found")
    for k in ("hook_variants", "storyboard", "adaptation_strategy", "product_name", "product_summary"):
        if k in payload and payload[k] is not None:
            current[k] = payload[k]
    updated = PakuriBlueprint.model_validate(current)
    synth = PakuriSynthesizer(store=store)
    return synth.save_edited_blueprint(updated).model_dump()


@app.post("/api/blueprints/{blueprint_id}/beats/{beat_number}/image")
async def generate_beat_image_route(
    blueprint_id: str,
    beat_number: int,
    req: BeatImageRequest,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    synth = PakuriSynthesizer(store=_store(project_id))
    try:
        bp = await synth.generate_beat_image(
            blueprint_id=blueprint_id,
            beat_number=beat_number,
            custom_prompt=req.prompt,
            use_reference_style=req.use_reference_style,
        )
        return bp.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/blueprints/{blueprint_id}/images")
async def generate_all_beat_images_route(
    blueprint_id: str,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> dict[str, Any]:
    synth = PakuriSynthesizer(store=_store(project_id))
    try:
        bp = await synth.generate_all_beat_images(blueprint_id)
        return bp.model_dump()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/blueprints/{blueprint_id}/artifact/{rel_path:path}")
def get_blueprint_artifact(
    blueprint_id: str,
    rel_path: str,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> FileResponse:
    store = _store(project_id)
    pkg = (store.blueprints_dir / blueprint_id).resolve()
    target = (pkg / rel_path).resolve()
    if not str(target).startswith(str(pkg)) or not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Blueprint artifact not found")
    return FileResponse(target)




@app.get("/api/blueprints/{blueprint_id}/sheet", response_class=HTMLResponse)
def get_blueprint_sheet(
    blueprint_id: str,
    project_id: str = Query(default=DEFAULT_PROJECT_ID),
) -> HTMLResponse:
    from viral_pakuri.sheet_renderer import render_ppm_sheet

    store = _store(project_id)
    try:
        bp = store.load_blueprint(blueprint_id)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Blueprint not found")
    return HTMLResponse(content=render_ppm_sheet(bp, store.project_id))


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def serve_index() -> FileResponse:
    index = STATIC_DIR / "index.html"
    if not index.exists():
        raise HTTPException(status_code=404, detail="Web UI assets not found")
    return FileResponse(index)

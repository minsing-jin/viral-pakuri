"""FastAPI backend for the Viral Pakuri Web Dissection Studio, Trend Radar & Hook Builder."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from viral_pakuri import __version__
from viral_pakuri.config import get_settings
from viral_pakuri.dissector import VideoDissector
from viral_pakuri.models import ResearchBrief
from viral_pakuri.research import DeepResearchEngine
from viral_pakuri.sandbox import SandboxRunner
from viral_pakuri.storage import WorkspaceStore, slugify
from viral_pakuri.synthesizer import PakuriSynthesizer
from viral_pakuri.trends import TrendRadarEngine

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="viral-pakuri Web Studio",
    version=__version__,
    description="Deep viral research, live Trend Radar, outlier detection, sandboxed video dissection, and Hook/Pakuri Blueprint builder.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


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


class BlueprintRequest(BaseModel):
    product_name: str
    product_summary: str
    target_audience: str = "tech builders, creators, and indie founders"
    promo_goal: str = "viral awareness and product signups"
    tone: str = "sharp, authentic, high-retention"
    research_run_id: str | None = None
    dissection_slugs: list[str] = Field(default_factory=list)


@app.get("/api/health")
def health() -> dict[str, Any]:
    s = get_settings()
    store = WorkspaceStore(s.resolve_workspace())
    sb = SandboxRunner(s)
    docker_ready = sb.docker_available()
    return {
        "status": "ok",
        "version": __version__,
        "workspace": str(store.root),
        "llm_configured": s.has_llm(),
        "llm_model": s.llm_model,
        "vlm_model": s.vlm_model,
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


@app.get("/api/workspace")
def list_workspace() -> dict[str, Any]:
    store = WorkspaceStore()
    return {
        "research": store.list_research(),
        "trends": store.list_trends(),
        "dissections": store.list_dissections(),
        "blueprints": store.list_blueprints(),
    }


# --- Deep Research ---
@app.post("/api/research")
async def run_research(brief: ResearchBrief) -> dict[str, Any]:
    engine = DeepResearchEngine()
    run = await engine.run(brief)
    return run.model_dump()


@app.get("/api/research/{run_id}")
def get_research(run_id: str) -> dict[str, Any]:
    store = WorkspaceStore()
    try:
        return store.load_research(run_id).model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Research run '{run_id}' not found")


# --- Live Trend Radar ---
@app.post("/api/trends")
async def run_trends(req: TrendRadarRequest) -> dict[str, Any]:
    engine = TrendRadarEngine()
    res = await engine.run(
        region=req.region,
        niche=req.niche,
        product_name=req.product_name,
        product_summary=req.product_summary,
    )
    return res.model_dump()


@app.get("/api/trends/{radar_id}")
def get_trends(radar_id: str) -> dict[str, Any]:
    store = WorkspaceStore()
    try:
        return store.load_trend_radar(radar_id).model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Trend radar '{radar_id}' not found")


# --- Video Dissection (Single + Batch + Upload) ---
@app.post("/api/dissect")
async def dissect_url(req: DissectUrlRequest) -> dict[str, Any]:
    dissector = VideoDissector()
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
async def dissect_batch(req: BatchDissectRequest) -> dict[str, Any]:
    dissector = VideoDissector()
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
) -> dict[str, Any]:
    store = WorkspaceStore()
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
def get_dissection(slug: str) -> dict[str, Any]:
    store = WorkspaceStore()
    try:
        return store.load_dissection(slug).model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Dissection '{slug}' not found")


@app.get("/api/dissections/{slug}/layer/{layer}")
def get_videomd_layer(
    slug: str,
    layer: Literal["VIDEO.md", "timeline", "content", "look", "sound", "pakuri"],
) -> PlainTextResponse:
    store = WorkspaceStore()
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


@app.get("/api/dissections/{slug}/artifact/{rel_path:path}")
def get_dissection_artifact(slug: str, rel_path: str) -> FileResponse:
    store = WorkspaceStore()
    pkg = (store.dissections_dir / slug).resolve()
    target = (pkg / rel_path).resolve()
    if not str(target).startswith(str(pkg)) or not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Artifact not found")
    return FileResponse(target)


# --- Hook Lab & Pakuri Blueprint ---
@app.post("/api/hooks")
async def create_hooks(req: HookLabRequest) -> dict[str, Any]:
    store = WorkspaceStore()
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
    )
    return {"hook_variants": [v.model_dump() for v in variants]}


@app.post("/api/blueprints")
async def create_blueprint(req: BlueprintRequest) -> dict[str, Any]:
    store = WorkspaceStore()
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
    )
    return bp.model_dump()


@app.get("/api/blueprints/{blueprint_id}")
def get_blueprint(blueprint_id: str) -> dict[str, Any]:
    store = WorkspaceStore()
    try:
        return store.load_blueprint(blueprint_id).model_dump()
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Blueprint not found")


@app.get("/api/blueprints/{blueprint_id}/md/{kind}")
def get_blueprint_md(blueprint_id: str, kind: Literal["formula", "blueprint"]) -> PlainTextResponse:
    store = WorkspaceStore()
    fname = "formula.md" if kind == "formula" else "promo-blueprint.md"
    target = store.blueprints_dir / blueprint_id / fname
    if not target.exists():
        raise HTTPException(status_code=404, detail="Markdown file not found")
    return PlainTextResponse(target.read_text(encoding="utf-8"))


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def serve_index() -> FileResponse:
    index = STATIC_DIR / "index.html"
    if not index.exists():
        raise HTTPException(status_code=404, detail="Web UI assets not found")
    return FileResponse(index)

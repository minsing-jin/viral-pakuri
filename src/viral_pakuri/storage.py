"""Project-scoped workspace storage manager for research runs, trends, video dissections, and pakuri blueprints."""

from __future__ import annotations

import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from viral_pakuri.config import get_settings
from viral_pakuri.models import (
    PakuriBlueprint,
    Project,
    ProjectBoard,
    ResearchRun,
    SwipePin,
    TrendRadarRun,
    VideoDissection,
)

DEFAULT_PROJECT_ID = "default"


def slugify(value: str, max_len: int = 48) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if not cleaned:
        cleaned = "item"
    return cleaned[:max_len].strip("-") or "item"


def make_id(prefix: str, label: str = "") -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    if label:
        return f"{prefix}-{stamp}-{slugify(label, 24)}"
    return f"{prefix}-{stamp}"


class WorkspaceStore:
    """Manages multiple isolated projects under `<workspace>/projects/<project_id>/`.

    Automatically migrates any legacy flat `<workspace>/{research,dissections,blueprints,trends}`
    directories into `projects/default/` on first access so no existing data is lost.
    """

    def __init__(
        self,
        root: Path | None = None,
        project_id: str | None = None,
    ) -> None:
        self.base_root = (root or get_settings().resolve_workspace()).resolve()
        self.base_root.mkdir(parents=True, exist_ok=True)
        self.projects_root = self.base_root / "projects"
        self.projects_root.mkdir(parents=True, exist_ok=True)

        self._migrate_legacy_flat_workspace()
        self.project_id = slugify(project_id or DEFAULT_PROJECT_ID, max_len=40)
        self.root = self.projects_root / self.project_id
        self.research_dir = self.root / "research"
        self.dissections_dir = self.root / "dissections"
        self.blueprints_dir = self.root / "blueprints"
        self.trends_dir = self.root / "trends"
        self._ensure_project_exists(self.project_id)

    def _migrate_legacy_flat_workspace(self) -> None:
        legacy_dirs = ("research", "dissections", "blueprints", "trends")
        default_dir = self.projects_root / DEFAULT_PROJECT_ID
        has_legacy = any(
            (self.base_root / name).exists() and any((self.base_root / name).iterdir())
            for name in legacy_dirs
        )
        if not has_legacy or (default_dir / "project.json").exists():
            return
        default_dir.mkdir(parents=True, exist_ok=True)
        inferred_name = "Default Project"
        inferred_prod = ""
        inferred_summary = ""
        for name in legacy_dirs:
            src = self.base_root / name
            dst = default_dir / name
            if src.exists() and any(src.iterdir()):
                if dst.exists():
                    for child in src.iterdir():
                        target = dst / child.name
                        if not target.exists():
                            shutil.move(str(child), str(target))
                    shutil.rmtree(src, ignore_errors=True)
                else:
                    shutil.move(str(src), str(dst))
        # Infer default project metadata from most recent migrated research run if present
        for rj in sorted((default_dir / "research").glob("*/research.json"), reverse=True):
            try:
                data = json.loads(rj.read_text(encoding="utf-8"))
                b = data.get("brief") or {}
                if b.get("product_name"):
                    inferred_name = b["product_name"]
                    inferred_prod = b["product_name"]
                    inferred_summary = b.get("product_summary", "")
                    break
            except Exception:
                continue

        proj = Project(
            project_id=DEFAULT_PROJECT_ID,
            name=inferred_name,
            product_name=inferred_prod,
            product_summary=inferred_summary,
        )
        (default_dir / "project.json").write_text(proj.model_dump_json(indent=2), encoding="utf-8")

    def _ensure_project_exists(self, pid: str) -> Project:
        pdir = self.projects_root / pid
        for sub in ("research", "dissections", "blueprints", "trends"):
            (pdir / sub).mkdir(parents=True, exist_ok=True)
        meta_path = pdir / "project.json"
        if not meta_path.exists():
            proj = Project(
                project_id=pid,
                name="Default Project" if pid == DEFAULT_PROJECT_ID else pid,
            )
            meta_path.write_text(proj.model_dump_json(indent=2), encoding="utf-8")
            return proj
        return Project.model_validate_json(meta_path.read_text(encoding="utf-8"))

    # --- Project Management ---
    def list_projects(self) -> list[dict[str, Any]]:
        self._ensure_project_exists(DEFAULT_PROJECT_ID)
        out: list[dict[str, Any]] = []
        for pjson in sorted(self.projects_root.glob("*/project.json")):
            try:
                proj = Project.model_validate_json(pjson.read_text(encoding="utf-8"))
                pdir = pjson.parent
                out.append(
                    {
                        **proj.model_dump(),
                        "counts": {
                            "research": len(list((pdir / "research").glob("*/research.json"))),
                            "dissections": len(list((pdir / "dissections").glob("*/dissection.json"))),
                            "blueprints": len(list((pdir / "blueprints").glob("*/blueprint.json"))),
                            "trends": len(list((pdir / "trends").glob("*/trends.json"))),
                        },
                    }
                )
            except Exception:
                continue
        out.sort(key=lambda x: (0 if x["project_id"] == DEFAULT_PROJECT_ID else 1, x.get("created_at", "")))
        return out

    def get_project(self, project_id: str | None = None) -> Project:
        pid = slugify(project_id or self.project_id, max_len=40)
        pjson = self.projects_root / pid / "project.json"
        if not pjson.exists():
            raise FileNotFoundError(f"Project '{pid}' not found")
        return Project.model_validate_json(pjson.read_text(encoding="utf-8"))

    def create_project(
        self,
        name: str,
        product_name: str = "",
        product_summary: str = "",
        target_audience: str = "tech builders, creators, and indie founders",
        promo_goal: str = "viral awareness and product signups",
        tone_and_aesthetic: str = "sharp, authentic, high-retention visual storytelling",
        project_id: str | None = None,
    ) -> Project:
        base_slug = slugify(project_id or name, max_len=36)
        pid = base_slug
        suffix = 2
        while (self.projects_root / pid / "project.json").exists():
            pid = f"{base_slug}-{suffix}"
            suffix += 1
        pdir = self.projects_root / pid
        for sub in ("research", "dissections", "blueprints", "trends"):
            (pdir / sub).mkdir(parents=True, exist_ok=True)
        proj = Project(
            project_id=pid,
            name=name.strip() or pid,
            product_name=product_name.strip() or name.strip(),
            product_summary=product_summary.strip(),
            target_audience=target_audience.strip() or "tech builders, creators, and indie founders",
            promo_goal=promo_goal.strip() or "viral awareness and product signups",
            tone_and_aesthetic=tone_and_aesthetic.strip() or "sharp, authentic, high-retention visual storytelling",
        )
        (pdir / "project.json").write_text(proj.model_dump_json(indent=2), encoding="utf-8")
        return proj

    def update_project(self, project_id: str, **updates: Any) -> Project:
        proj = self.get_project(project_id)
        data = proj.model_dump()
        for k, v in updates.items():
            if k in data and k not in ("project_id", "created_at") and v is not None:
                data[k] = v
        updated = Project.model_validate(data)
        (self.projects_root / proj.project_id / "project.json").write_text(
            updated.model_dump_json(indent=2), encoding="utf-8"
        )
        return updated

    def delete_project(self, project_id: str) -> None:
        pid = slugify(project_id, max_len=40)
        if pid == DEFAULT_PROJECT_ID:
            raise ValueError("Cannot delete the default project.")
        pdir = self.projects_root / pid
        if not pdir.exists():
            raise FileNotFoundError(f"Project '{pid}' not found")
        shutil.rmtree(pdir)


    # --- Project Remix Board (Swipe Pins & Node Connections) ---
    def load_board(self) -> ProjectBoard:
        path = self.root / "board.json"
        if path.exists():
            try:
                board = ProjectBoard.model_validate_json(path.read_text(encoding="utf-8"))
                # Prune stale refs while auto-connecting newly dissected videos if empty
                valid_dis = {d["slug"] for d in self.list_dissections()}
                valid_runs = {r["run_id"] for r in self.list_research()}
                board.connected_dissections = [s for s in board.connected_dissections if s in valid_dis]
                board.connected_runs = [r for r in board.connected_runs if r in valid_runs]
                return board
            except Exception:
                pass
        # Default: auto-connect latest research run and up to 4 dissections
        runs = self.list_research()
        dis = self.list_dissections()
        board = ProjectBoard(
            project_id=self.project_id,
            connected_runs=[runs[0]["run_id"]] if runs else [],
            connected_dissections=[d["slug"] for d in dis[:4]],
            pins=[],
        )
        self.save_board(board)
        return board

    def save_board(self, board: ProjectBoard) -> Path:
        path = self.root / "board.json"
        path.write_text(board.model_dump_json(indent=2), encoding="utf-8")
        return path

    def add_pin(self, pin: SwipePin) -> ProjectBoard:
        board = self.load_board()
        # Deduplicate by url or pin_id
        if pin.url and any(p.url == pin.url for p in board.pins):
            return board
        board.pins.insert(0, pin)
        self.save_board(board)
        return board

    def remove_pin(self, pin_id: str) -> ProjectBoard:
        board = self.load_board()
        board.pins = [p for p in board.pins if p.pin_id != pin_id]
        self.save_board(board)
        return board

    def toggle_pin(self, pin_id: str) -> ProjectBoard:
        board = self.load_board()
        for p in board.pins:
            if p.pin_id == pin_id:
                p.connected = not p.connected
        self.save_board(board)
        return board

    # --- Research ---
    def save_research(self, run: ResearchRun) -> Path:
        run_dir = self.research_dir / run.run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / "research.json"
        path.write_text(run.model_dump_json(indent=2), encoding="utf-8")
        md_path = run_dir / "RESEARCH.md"
        md_path.write_text(self._render_research_md(run), encoding="utf-8")
        return path

    def load_research(self, run_id: str) -> ResearchRun:
        path = self.research_dir / run_id / "research.json"
        return ResearchRun.model_validate_json(path.read_text(encoding="utf-8"))

    def list_research(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for p in sorted(self.research_dir.glob("*/research.json"), reverse=True):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                out.append(
                    {
                        "run_id": data["run_id"],
                        "created_at": data.get("created_at"),
                        "product_name": data.get("brief", {}).get("product_name", ""),
                        "total_items": len(data.get("items", [])),
                        "outliers": len(data.get("outliers", [])),
                        "top_performers": len(data.get("top_performers", [])),
                        "platform_counts": data.get("platform_counts", {}),
                    }
                )
            except Exception:
                continue
        return out

    # --- Dissections ---
    def dissection_dir(self, slug: str) -> Path:
        d = self.dissections_dir / slug
        d.mkdir(parents=True, exist_ok=True)
        return d

    def save_dissection(self, dissection: VideoDissection) -> Path:
        d = self.dissection_dir(dissection.slug)
        path = d / "dissection.json"
        path.write_text(dissection.model_dump_json(indent=2), encoding="utf-8")
        return path

    def load_dissection(self, slug: str) -> VideoDissection:
        path = self.dissections_dir / slug / "dissection.json"
        return VideoDissection.model_validate_json(path.read_text(encoding="utf-8"))

    def list_dissections(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for p in sorted(self.dissections_dir.glob("*/dissection.json"), reverse=True):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                out.append(
                    {
                        "slug": data["slug"],
                        "created_at": data.get("created_at"),
                        "title": data.get("title", ""),
                        "platform": data.get("platform", ""),
                        "duration_s": data.get("duration_s", 0),
                        "shot_count": data.get("shot_count", 0),
                        "cuts_per_minute": data.get("cuts_per_minute", 0),
                        "videomd_valid": data.get("videomd_valid", False),
                        "dominant_palette": data.get("dominant_palette", [])[:5],
                        "hook_archetype": data.get("hook", {}).get("archetype", ""),
                    }
                )
            except Exception:
                continue
        return out

    # --- Blueprints ---
    def save_blueprint(
        self,
        blueprint: PakuriBlueprint,
        formula_md: str,
        blueprint_md: str,
    ) -> Path:
        d = self.blueprints_dir / blueprint.blueprint_id
        d.mkdir(parents=True, exist_ok=True)
        formula_path = d / "formula.md"
        bp_md_path = d / "promo-blueprint.md"
        formula_path.write_text(formula_md, encoding="utf-8")
        bp_md_path.write_text(blueprint_md, encoding="utf-8")
        blueprint.formula_md_path = str(formula_path)
        blueprint.blueprint_md_path = str(bp_md_path)
        json_path = d / "blueprint.json"
        json_path.write_text(blueprint.model_dump_json(indent=2), encoding="utf-8")
        return json_path

    def load_blueprint(self, blueprint_id: str) -> PakuriBlueprint:
        path = self.blueprints_dir / blueprint_id / "blueprint.json"
        return PakuriBlueprint.model_validate_json(path.read_text(encoding="utf-8"))

    def list_blueprints(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for p in sorted(self.blueprints_dir.glob("*/blueprint.json"), reverse=True):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                out.append(
                    {
                        "blueprint_id": data["blueprint_id"],
                        "created_at": data.get("created_at"),
                        "product_name": data.get("product_name", ""),
                        "hook_count": len(data.get("hook_variants", [])),
                        "beat_count": len(data.get("storyboard", [])),
                        "source_dissections": data.get("source_dissections", []),
                    }
                )
            except Exception:
                continue
        return out

    # --- Trends ---
    def save_trend_radar(self, run: TrendRadarRun) -> Path:
        d = self.trends_dir / run.radar_id
        d.mkdir(parents=True, exist_ok=True)
        path = d / "trends.json"
        path.write_text(run.model_dump_json(indent=2), encoding="utf-8")
        return path

    def load_trend_radar(self, radar_id: str) -> TrendRadarRun:
        path = self.trends_dir / radar_id / "trends.json"
        return TrendRadarRun.model_validate_json(path.read_text(encoding="utf-8"))

    def list_trends(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for p in sorted(self.trends_dir.glob("*/trends.json"), reverse=True):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                out.append(
                    {
                        "radar_id": data["radar_id"],
                        "created_at": data.get("created_at"),
                        "region": data.get("region", "US"),
                        "niche": data.get("niche", ""),
                        "signal_count": len(data.get("signals", [])),
                        "source_counts": data.get("source_counts", {}),
                    }
                )
            except Exception:
                continue
        return out

    def _render_research_md(self, run: ResearchRun) -> str:
        lines = [
            f"# Deep Research Report: {run.brief.product_name}",
            "",
            f"- **Project**: `{self.project_id}`",
            f"- **Run ID**: `{run.run_id}`",
            f"- **Product**: {run.brief.product_summary}",
            f"- **Audience**: {run.brief.target_audience}",
            f"- **Promo Goal**: {run.brief.promo_goal}",
            f"- **Intent Thesis**: {run.plan.intent_thesis}",
            f"- **Platform Counts**: {run.platform_counts}",
            "",
        ]
        if run.synthesis_summary:
            lines += ["## Executive Synthesis", "", run.synthesis_summary, ""]
        lines += [
            "## Top Statistical Outliers (Low-Follower / High-Lift Breakouts)",
            "",
            "| Platform | Title | Author | Views/Score | Outlier Ratio | Viral Score | Mod-Z | Intent Fit | URL |",
            "|---|---|---|---:|---:|---:|---:|---:|---|",
        ]
        for item in run.outliers[:15]:
            title = item.title.replace("|", " ")[:60]
            lines.append(
                f"| {item.platform} | {title} | {item.author[:20]} | {item.views:,} | "
                f"{item.metrics.outlier_ratio:.2f}x | {item.metrics.viral_score:.0f} | "
                f"{item.metrics.modified_z_score:.1f} | {item.intent_fit_score:.0f} | {item.url} |"
            )
        lines += [
            "",
            "## Proven Top Performers",
            "",
            "| Platform | Title | Author | Views/Score | Outlier Ratio | Intent Fit | URL |",
            "|---|---|---|---:|---:|---:|---|",
        ]
        for item in run.top_performers[:15]:
            title = item.title.replace("|", " ")[:60]
            lines.append(
                f"| {item.platform} | {title} | {item.author[:20]} | {item.views:,} | "
                f"{item.metrics.outlier_ratio:.2f}x | {item.intent_fit_score:.0f} | {item.url} |"
            )
        return "\n".join(lines) + "\n"

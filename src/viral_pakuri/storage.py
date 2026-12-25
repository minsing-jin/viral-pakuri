"""Workspace storage manager for research runs, video dissections, and pakuri blueprints."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from viral_pakuri.config import get_settings
from viral_pakuri.models import PakuriBlueprint, ResearchRun, TrendRadarRun, VideoDissection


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
    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or get_settings().resolve_workspace()).resolve()
        self.research_dir = self.root / "research"
        self.dissections_dir = self.root / "dissections"
        self.blueprints_dir = self.root / "blueprints"
        self.trends_dir = self.root / "trends"
        for d in (self.research_dir, self.dissections_dir, self.blueprints_dir, self.trends_dir):
            d.mkdir(parents=True, exist_ok=True)

    # --- Research ---
    def save_research(self, run: ResearchRun) -> Path:
        run_dir = self.research_dir / run.run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        path = run_dir / "research.json"
        path.write_text(run.model_dump_json(indent=2), encoding="utf-8")
        # Also write human/agent readable summary markdown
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

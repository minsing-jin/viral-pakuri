"""Unit & integration tests for outlier math, VIDEO.md validation, and core dissection/blueprint contracts."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from viral_pakuri.adapters.base import ChannelBaseline
from viral_pakuri.dissector import VideoDissector
from viral_pakuri.models import ContentItem
from viral_pakuri.outliers import compute_modified_z, compute_viral_score, score_items
from viral_pakuri.storage import WorkspaceStore
from viral_pakuri.synthesizer import PakuriSynthesizer


def test_outlier_scoring_separates_breakout_and_flags_non_replicable() -> None:
    items = [
        ContentItem(
            id="yt:normal1",
            platform="youtube",
            url="https://youtube.com/watch?v=normal1",
            title="Weekly devlog episode 12",
            author="SmallDev",
            author_id="ch1",
            author_followers=2_000,
            views=1_500,
            likes=80,
            comments=10,
            age_days=14,
            has_video=True,
        ),
        ContentItem(
            id="yt:breakout",
            platform="youtube",
            url="https://youtube.com/watch?v=breakout",
            title="How I built a 10x faster video analyzer in 48 hours",
            author="SmallDev",
            author_id="ch1",
            author_followers=2_000,
            views=95_000,
            likes=4_200,
            comments=310,
            age_days=7,
            has_video=True,
        ),
        ContentItem(
            id="yt:giveaway",
            platform="youtube",
            url="https://youtube.com/watch?v=giveaway",
            title="MEGA GIVEAWAY! Win a free MacBook Pro",
            author="HypeCh",
            author_id="ch2",
            author_followers=50_000,
            views=120_000,
            likes=5_000,
            comments=800,
            age_days=5,
            has_video=True,
        ),
    ]
    baselines = {
        "yt:breakout": ChannelBaseline(
            entity_id="ch1:videos",
            platform="youtube",
            sample_size=10,
            views_samples=[1200, 1400, 1500, 1800, 1100, 1600, 1350, 1900, 1450, 1550],
            followers=2000,
            source="channel_videos_median",
        )
    }

    scored, outliers, tops = score_items(items, baselines)
    by_id = {x.id: x for x in scored}

    assert by_id["yt:breakout"].metrics.is_statistical_outlier is True
    assert by_id["yt:breakout"].metrics.outlier_ratio > 50.0
    assert by_id["yt:breakout"].metrics.follower_leverage == pytest.approx(47.5)
    assert by_id["yt:breakout"].metrics.viral_score == 100.0
    assert by_id["yt:breakout"].metrics.modified_z_score > 10.0

    assert "giveaway_or_sweepstake" in by_id["yt:giveaway"].metrics.replicability_flags
    assert by_id["yt:giveaway"].metrics.replicability_score < 85.0
    assert any(x.id == "yt:breakout" for x in outliers)
    assert len(tops) >= 1


def test_viral_score_and_modified_z_bounds() -> None:
    assert compute_viral_score(1.0) == 50.0
    assert compute_viral_score(2.0) == 75.0
    assert compute_viral_score(4.0) == 100.0
    assert compute_viral_score(100.0) == 100.0
    assert compute_modified_z(100.0, [10, 12, 11, 9, 10, 13]) > 20.0


@pytest.mark.asyncio
async def test_local_video_dissection_produces_valid_videomd_and_blueprint(tmp_path: Path) -> None:
    # Generate a deterministic 6-second 3-scene synthetic test clip with ffmpeg (distinct colors + motion)
    clip = tmp_path / "demo_promo.mp4"
    ffmpeg = VideoDissector().settings.find_ffmpeg()
    cmd = [
        ffmpeg,
        "-y",
        "-f", "lavfi", "-i", "color=c=#1a202c:s=640x360:d=2",
        "-f", "lavfi", "-i", "color=c=#ff5e3a:s=640x360:d=2",
        "-f", "lavfi", "-i", "testsrc2=size=640x360:duration=2:rate=24",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=6",
        "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
        "-map", "[v]", "-map", "3:a",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
        "-c:a", "aac", "-shortest",
        str(clip),
    ]
    subprocess.run(cmd, check=True, capture_output=True)

    store = WorkspaceStore(tmp_path / "runs")
    dissector = VideoDissector(store=store)
    dis = await dissector.dissect(str(clip), title_override="Synthetic 3-Scene Promo", skip_vlm=True)

    assert dis.videomd_valid is True, f"videomd.check errors: {dis.videomd_errors}"
    assert dis.shot_count >= 2
    assert len(dis.dominant_palette) >= 2
    assert (Path(dis.package_dir) / "VIDEO.md").exists()
    assert (Path(dis.package_dir) / "data" / "timeline.json").exists()
    assert (Path(dis.package_dir) / "frames" / "hook_sheet.jpg").exists()

    # Synthesize a full blueprint from the dissection (offline heuristic mode safe)
    synth = PakuriSynthesizer(store=store)
    bp = await synth.synthesize_blueprint(
        product_name="TestTool",
        product_summary="Automated creative teardown tool",
        dissections=[dis],
    )
    assert len(bp.hook_variants) >= 3
    assert len(bp.reference_summaries) == 1
    assert bp.storyboard[0].source_slug == dis.slug
    assert len(bp.storyboard) >= 5
    assert bp.formula_md_path and Path(bp.formula_md_path).exists()
    assert bp.blueprint_md_path and Path(bp.blueprint_md_path).exists()


def test_project_isolation(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    s_default = WorkspaceStore(root)
    p2 = s_default.create_project(name="App B", product_name="App B", product_summary="Second campaign")
    assert p2.project_id == "app-b"
    assert len(s_default.list_projects()) == 2

    s_b = WorkspaceStore(root, project_id=p2.project_id)
    assert s_b.root != s_default.root
    assert s_b.list_research() == []
    assert s_b.list_dissections() == []

    s_default.delete_project(p2.project_id)
    assert len(s_default.list_projects()) == 1


def test_project_board_pins_and_connections(tmp_path: Path) -> None:
    from viral_pakuri.models import SwipePin

    store = WorkspaceStore(tmp_path / "ws", project_id="board-test")
    b = store.add_pin(SwipePin(pin_id="pin-1", kind="video", platform="youtube", title="507x Demo", url="https://youtube.com/watch?v=abc", outlier_ratio=507.2))
    assert len(b.pins) == 1 and b.pins[0].connected is True
    b2 = store.toggle_pin("pin-1")
    assert b2.pins[0].connected is False
    b3 = store.remove_pin("pin-1")
    assert b3.pins == []


def test_best_cases_and_launch_strategy() -> None:
    from viral_pakuri.best_cases import get_best_cases

    all_cases = get_best_cases()
    assert len(all_cases) >= 12
    assert len(get_best_cases("kinetic_ui")) >= 3
    assert all(c.url.startswith("https://www.youtube.com/watch?v=") for c in all_cases)


def test_rea_video_module_adapter() -> None:
    from viral_pakuri.rea_module import ReaVideoModule, _normalize_label

    assert _normalize_label("code_render") == "code_render"
    assert _normalize_label("live") == "live_action"
    assert _normalize_label("ai") == "ai_video"
    mod = ReaVideoModule()
    assert isinstance(mod.installed, bool)


def test_provider_aware_defaults_and_optional_sandbox() -> None:
    from viral_pakuri.config import Settings

    s_or = Settings(_env_file=None, OPENROUTER_API_KEY="k", OPENAI_API_KEY=None, GEMINI_API_KEY=None, PAKURI_LLM_MODEL=None, PAKURI_VLM_MODEL=None)
    assert s_or.active_provider() == "openrouter"
    assert s_or.resolved_llm_model() == "google/gemini-3.8-flash"
    assert s_or.sandbox_mode == "local"

    s_oa = Settings(_env_file=None, OPENROUTER_API_KEY=None, OPENAI_API_KEY="k", GEMINI_API_KEY=None, PAKURI_LLM_MODEL=None, PAKURI_VLM_MODEL=None)
    assert s_oa.active_provider() == "openai"
    assert s_oa.resolved_llm_model() == "gpt-4o-mini"

    s_gem = Settings(_env_file=None, OPENROUTER_API_KEY=None, OPENAI_API_KEY=None, GEMINI_API_KEY="k", PAKURI_LLM_MODEL=None, PAKURI_VLM_MODEL=None)
    assert s_gem.active_provider() == "gemini"
    assert s_gem.resolved_llm_model() == "gemini-3.8-flash"


def test_director_intake_fallback_category_channel_fit() -> None:
    from viral_pakuri.intake import ChatTurn, IntakeChatRequest, _heuristic_fallback

    r1 = _heuristic_fallback(IntakeChatRequest(language="ko", messages=[ChatTurn(role="user", content="매장 가격표 찍는 B2C 쇼핑 앱")]))
    assert r1.ready is False
    assert len(r1.chips) >= 2

    r2 = _heuristic_fallback(
        IntakeChatRequest(
            language="ko",
            messages=[
                ChatTurn(role="user", content="매장 가격표 찍는 B2C 쇼핑 앱"),
                ChatTurn(role="assistant", content="포맷을 골라주세요"),
                ChatTurn(role="user", content="15초 현장 날것 POV"),
            ],
        )
    )
    assert r2.ready is True and r2.order is not None
    assert r2.order.category == "b2c_app"
    assert "tiktok" in r2.order.platforms and "x" not in r2.order.platforms

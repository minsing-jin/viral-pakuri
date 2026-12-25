"""Real-time Trend Radar collecting live viral momentum across Google Trends, YouTube Shorts,
TikTok Trending, and Hacker News — with optional product-tailored promo/meme angle mapping.
"""

from __future__ import annotations

import asyncio
import json
import xml.etree.ElementTree as ET
from collections import Counter

import httpx

from viral_pakuri.adapters.tiktok import TikTokAdapter
from viral_pakuri.adapters.youtube import YouTubeAdapter
from viral_pakuri.config import Settings, get_settings
from viral_pakuri.llm import LLMClient
from viral_pakuri.models import PlannedQuery, TrendRadarRun, TrendSignal
from viral_pakuri.storage import WorkspaceStore, make_id

HT_NS = "{https://trends.google.com/trending/rss}"


class TrendRadarEngine:
    def __init__(
        self,
        settings: Settings | None = None,
        store: WorkspaceStore | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.store = store or WorkspaceStore(self.settings.resolve_workspace())
        self.llm = LLMClient(self.settings)
        self.yt = YouTubeAdapter(self.settings)
        self.tt = TikTokAdapter(self.settings)

    async def _fetch_google_trends(self, region: str = "US", limit: int = 10) -> tuple[list[TrendSignal], list[str]]:
        url = f"https://trends.google.com/trending/rss?geo={region.upper()}"
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            try:
                resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
                resp.raise_for_status()
                root = ET.fromstring(resp.text)
            except Exception as exc:
                return [], [f"Google Trends RSS ({region}) failed: {exc}"]

            signals: list[TrendSignal] = []
            for idx, item in enumerate(root.findall(".//item")[:limit]):
                title = (item.findtext("title") or "").strip()
                if not title:
                    continue
                traffic = (item.findtext(f"{HT_NS}approx_traffic") or "").strip()
                pic = (item.findtext(f"{HT_NS}picture") or "").strip() or None
                news_url = (
                    item.findtext(f".//{HT_NS}news_item_url")
                    or item.findtext("link")
                    or f"https://trends.google.com/trends/explore?q={title}&geo={region.upper()}"
                )
                # Parse approximate numeric volume for sorting
                vol = 0
                digits = "".join(ch for ch in traffic if ch.isdigit())
                if digits:
                    vol = int(digits)
                    if "K" in traffic.upper():
                        vol *= 1_000
                    elif "M" in traffic.upper():
                        vol *= 1_000_000
                signals.append(
                    TrendSignal(
                        id=f"gt:{region}:{idx}:{title[:20]}",
                        source="google_trends",
                        title=title,
                        url=news_url,
                        region=region.upper(),
                        traffic_label=traffic or "trending",
                        views=vol,
                        has_video=False,
                        thumbnail_url=pic,
                        author=f"Google Trends ({region.upper()})",
                    )
                )
            return signals, []

    async def _fetch_youtube_shorts_trending(
        self,
        region: str = "US",
        niche: str = "",
        limit: int = 12,
    ) -> tuple[list[TrendSignal], list[str]]:
        lang = "ko" if region.upper() == "KR" else ("ja" if region.upper() == "JP" else "en")
        query_str = f"{niche} #shorts" if niche.strip() else ("인기 쇼츠 #shorts" if lang == "ko" else "viral trending #shorts")
        q = PlannedQuery(
            platform="youtube",
            query=query_str,
            angle="adjacent_viral",
            content_format="shorts",
        )
        items, notes = await self.yt.search(
            q, limit=limit, language=lang, region=region.upper(), upload_window="week"
        )
        # Sort by highest views from this past week
        items.sort(key=lambda x: x.views, reverse=True)
        signals = [
            TrendSignal(
                id=f"yts:{it.id}",
                source="youtube_shorts",
                title=it.title,
                url=it.url,
                region=region.upper(),
                traffic_label=f"{it.views:,} views (7d)",
                views=it.views,
                likes=it.likes,
                comments=it.comments,
                duration_s=it.duration_s,
                has_video=True,
                thumbnail_url=f"https://i.ytimg.com/vi/{it.id[3:]}/mqdefault.jpg"
                if it.id.startswith("yt:")
                else it.thumbnail_url,
                author=it.author,
            )
            for it in items[:limit]
        ]
        return signals, notes

    async def _fetch_tiktok_trending(
        self, region: str = "US", limit: int = 10
    ) -> tuple[list[TrendSignal], list[str]]:
        items, notes = await self.tt.fetch_trending(region=region, count=limit)
        items.sort(key=lambda x: x.views, reverse=True)
        signals = [
            TrendSignal(
                id=f"ttt:{it.id}",
                source="tiktok_trending",
                title=it.title,
                url=it.url,
                region=region.upper(),
                traffic_label=f"{it.views:,} plays",
                views=it.views,
                likes=it.likes,
                comments=it.comments,
                duration_s=it.duration_s,
                has_video=True,
                thumbnail_url=it.thumbnail_url,
                author=it.author,
            )
            for it in items[:limit]
        ]
        return signals, notes

    async def _fetch_hackernews(self, niche: str = "", limit: int = 8) -> tuple[list[TrendSignal], list[str]]:
        async with httpx.AsyncClient(timeout=12.0) as client:
            try:
                if niche.strip():
                    resp = await client.get(
                        "https://hn.algolia.com/api/v1/search_by_date",
                        params={"query": niche, "tags": "story", "hitsPerPage": limit},
                    )
                else:
                    resp = await client.get(
                        "https://hn.algolia.com/api/v1/search",
                        params={"tags": "front_page", "hitsPerPage": limit},
                    )
                resp.raise_for_status()
                hits = resp.json().get("hits", [])
            except Exception as exc:
                return [], [f"Hacker News fetch failed: {exc}"]

            signals: list[TrendSignal] = []
            for h in hits[:limit]:
                oid = h.get("objectID")
                title = str(h.get("title") or "").strip()
                if not title:
                    continue
                pts = int(h.get("points") or 0)
                cm = int(h.get("num_comments") or 0)
                signals.append(
                    TrendSignal(
                        id=f"hn:{oid}",
                        source="hackernews",
                        title=title,
                        url=h.get("url") or f"https://news.ycombinator.com/item?id={oid}",
                        region="GLOBAL",
                        traffic_label=f"{pts} pts · {cm} comments",
                        views=pts * 120,
                        likes=pts,
                        comments=cm,
                        has_video=False,
                        author=str(h.get("author") or "hn"),
                    )
                )
            return signals, []

    async def _attach_promo_angles(
        self, signals: list[TrendSignal], product_name: str, product_summary: str
    ) -> None:
        if not self.llm.available or not signals:
            return
        compact = [{"id": s.id, "source": s.source, "title": s.title[:120]} for s in signals[:20]]
        system = (
            "You are a viral newsjacking & short-form creative strategist. "
            "For each live trend signal, write a sharp 1-sentence promotional hook angle connecting "
            "that trend/format to the user's product (if irrelevant, suggest borrowing only its visual/editing hook). "
            "Return JSON: {angles: [{id, promo_angle}]}"
        )
        user = f"Product: {product_name} — {product_summary}\nTrends:\n{json.dumps(compact, ensure_ascii=False)}"
        try:
            data = await self.llm.complete_json(system=system, user=user, temperature=0.4)
            by_id = {s.id: s for s in signals}
            for row in data.get("angles") or []:
                sid = row.get("id")
                if sid in by_id and row.get("promo_angle"):
                    by_id[sid].promo_angle = str(row["promo_angle"])[:200]
        except Exception:
            pass

    async def run(
        self,
        region: str = "US",
        niche: str = "",
        product_name: str | None = None,
        product_summary: str | None = None,
    ) -> TrendRadarRun:
        results = await asyncio.gather(
            self._fetch_youtube_shorts_trending(region=region, niche=niche, limit=12),
            self._fetch_tiktok_trending(region=region, limit=10),
            self._fetch_google_trends(region=region, limit=10),
            self._fetch_hackernews(niche=niche, limit=8),
            return_exceptions=True,
        )
        signals: list[TrendSignal] = []
        notes: list[str] = []
        for res in results:
            if isinstance(res, Exception):
                notes.append(str(res))
                continue
            sigs, nts = res
            signals.extend(sigs)
            notes.extend(nts)

        if product_name and product_summary:
            await self._attach_promo_angles(signals, product_name, product_summary)

        counts = dict(Counter(s.source for s in signals))
        run_obj = TrendRadarRun(
            radar_id=make_id("trend", f"{region}-{niche or 'global'}"),
            region=region.upper(),
            niche=niche,
            product_name=product_name,
            signals=signals,
            source_counts=counts,
            notes=list(dict.fromkeys(notes)),
        )
        self.store.save_trend_radar(run_obj)
        return run_obj

"""Direct TikTok trending & discovery adapter (keyless tikwm public API + TikTok oEmbed)."""

from __future__ import annotations

import asyncio
import re
from datetime import datetime, timezone
from typing import Any

import httpx

from viral_pakuri.adapters.base import BaseAdapter
from viral_pakuri.config import Settings, get_settings
from viral_pakuri.models import ContentItem, PlannedQuery

TIKTOK_URL_RE = re.compile(r"https?://(?:www\.|vm\.|vt\.)?tiktok\.com/", re.I)


class TikTokAdapter(BaseAdapter):
    platform = "tiktok"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._sem = asyncio.Semaphore(3)

    def _parse_tikwm_video(self, v: dict[str, Any], query: PlannedQuery) -> ContentItem | None:
        vid = str(v.get("video_id") or v.get("id") or "")
        if not vid:
            return None
        author_obj = v.get("author") or {}
        uid = str(author_obj.get("unique_id") or author_obj.get("nickname") or "creator")
        title = str(v.get("title") or "").strip() or f"TikTok @{uid} #{vid[-6:]}"
        created = v.get("create_time")
        pub, age = None, None
        if created:
            try:
                dt = datetime.fromtimestamp(float(created), tz=timezone.utc)
                pub = dt.isoformat()
                age = max(0.1, (datetime.now(timezone.utc) - dt).total_seconds() / 86400)
            except Exception:
                pass
        dur = float(v.get("duration") or 0) or None
        url = f"https://www.tiktok.com/@{uid}/video/{vid}"
        return ContentItem(
            id=f"tt:{vid}",
            platform="tiktok",
            url=url,
            title=title[:180],
            text=title,
            author=f"@{uid}",
            author_id=str(author_obj.get("id") or uid),
            author_url=f"https://www.tiktok.com/@{uid}",
            published_at=pub,
            age_days=age,
            duration_s=dur,
            is_short=True,
            has_video=True,
            thumbnail_url=v.get("cover") or v.get("origin_cover"),
            views=int(v.get("play_count") or 0),
            likes=int(v.get("digg_count") or 0),
            comments=int(v.get("comment_count") or 0),
            shares=int(v.get("share_count") or 0),
            discovered_by_query=query.query,
            discovered_angle=query.angle,
            raw_extra={"music_title": (v.get("music_info") or {}).get("title")},
        )

    async def fetch_trending(
        self, region: str = "US", count: int = 12
    ) -> tuple[list[ContentItem], list[str]]:
        notes: list[str] = []
        q = PlannedQuery(platform="tiktok", query=f"trending:{region}", angle="adjacent_viral")
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            try:
                async with self._sem:
                    resp = await client.get(
                        "https://www.tikwm.com/api/feed/list",
                        params={"region": region.upper(), "count": min(count, 20)},
                        headers={"User-Agent": "Mozilla/5.0"},
                    )
                if resp.status_code != 200:
                    return [], [f"TikTok trending feed HTTP {resp.status_code}"]
                data = resp.json().get("data")
                vids = data if isinstance(data, list) else (data or {}).get("videos", [])
                items = [
                    it
                    for v in vids
                    if isinstance(v, dict) and (it := self._parse_tikwm_video(v, q)) is not None
                ]
                return items[:count], notes
            except Exception as exc:
                return [], [f"TikTok trending feed failed: {exc}"]

    async def search(
        self,
        query: PlannedQuery,
        limit: int = 15,
        language: str = "en",
        region: str = "US",
        upload_window: str = "year",
    ) -> tuple[list[ContentItem], list[str]]:
        notes: list[str] = []
        async with httpx.AsyncClient(timeout=16.0, follow_redirects=True) as client:
            # 1. Try tikwm keyword search (POST form avoids empty GET rate-limit)
            try:
                async with self._sem:
                    resp = await client.post(
                        "https://www.tikwm.com/api/feed/search",
                        data={"keywords": query.query, "count": min(limit, 20), "cursor": 0},
                        headers={"User-Agent": "Mozilla/5.0"},
                    )
                if resp.status_code == 200 and resp.text.strip().startswith("{"):
                    j = resp.json()
                    data = j.get("data")
                    vids = (data or {}).get("videos", []) if isinstance(data, dict) else []
                    items = [
                        it
                        for v in vids
                        if isinstance(v, dict) and (it := self._parse_tikwm_video(v, query))
                    ]
                    if items:
                        return items[:limit], notes
            except Exception:
                pass

            # 2. Fallback: regional viral feed filtered/ranked for freshness
            items, t_notes = await self.fetch_trending(region=region, count=min(limit, 10))
            if items:
                notes.append(
                    f"TikTok keyword search rate-limited for '{query.query}'; included live regional TikTok viral feed."
                )
            return items, notes + t_notes

    async def resolve_url(self, url: str) -> ContentItem | None:
        if not TIKTOK_URL_RE.search(url):
            return None
        q = PlannedQuery(platform="tiktok", query="reference_url", angle="direct_niche")
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            try:
                resp = await client.post(
                    "https://www.tikwm.com/api/",
                    data={"url": url},
                    headers={"User-Agent": "Mozilla/5.0"},
                )
                if resp.status_code == 200 and resp.text.strip().startswith("{"):
                    d = resp.json().get("data")
                    if isinstance(d, dict) and (d.get("id") or d.get("video_id")):
                        return self._parse_tikwm_video(d, q)
            except Exception:
                pass
            try:
                resp = await client.get(
                    "https://www.tiktok.com/oembed",
                    params={"url": url},
                    headers={"User-Agent": "Mozilla/5.0"},
                )
                if resp.status_code == 200:
                    d = resp.json()
                    vid = str(d.get("embed_product_id") or abs(hash(url)) % 10**10)
                    return ContentItem(
                        id=f"tt:{vid}",
                        platform="tiktok",
                        url=url,
                        title=str(d.get("title") or "TikTok Video")[:180],
                        author=str(d.get("author_name") or ""),
                        author_url=d.get("author_url"),
                        is_short=True,
                        has_video=True,
                        thumbnail_url=d.get("thumbnail_url"),
                        views=1000,
                        discovered_by_query="reference_url",
                        discovered_angle="direct_niche",
                    )
            except Exception:
                return None
        return None

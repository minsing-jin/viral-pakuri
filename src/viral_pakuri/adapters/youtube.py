"""Keyless YouTube Innertube + optional Data API v3 direct-discovery adapter.

Innertube protobuf search-param encoding and channel tab pagination adapted from the
open-source patterns in `jindratilk/youtube-research-mcp` (MIT) and `codelasak/openoutlier` (MIT).
"""

from __future__ import annotations

import asyncio
import base64
import re
from datetime import datetime, timezone
from typing import Any

import httpx

from viral_pakuri.adapters.base import BaseAdapter, ChannelBaseline
from viral_pakuri.config import Settings, get_settings
from viral_pakuri.models import ContentItem, PlannedQuery

INNERTUBE_BASE = "https://www.youtube.com/youtubei/v1"
WEB_CLIENT_VERSION = "2.20261201.01.00"
TAB_PARAMS = {
    "videos": "EgZ2aWRlb3PyBgQKAjoA",
    "shorts": "EgZzaG9ydHPyBgUKA5oBAA%3D%3D",
}

UPLOAD_DATE_MAP = {"hour": 1, "today": 2, "week": 3, "month": 4, "year": 5}
DURATION_MAP = {"short": 1, "long": 2, "medium": 3}


def _varint(value: int) -> bytes:
    out = bytearray()
    while True:
        b = value & 0x7F
        value >>= 7
        if value:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def _field_varint(field_num: int, value: int) -> bytes:
    return _varint((field_num << 3) | 0) + _varint(value)


def _field_bytes(field_num: int, payload: bytes) -> bytes:
    return _varint((field_num << 3) | 2) + _varint(len(payload)) + payload


def encode_search_params(
    upload_window: str = "year",
    duration: str | None = None,
    sort_by_views: bool = False,
) -> str:
    """Encode YouTube Innertube search `params` (sp=) protobuf in base64."""
    inner = bytearray()
    if upload_window in UPLOAD_DATE_MAP:
        inner.extend(_field_varint(1, UPLOAD_DATE_MAP[upload_window]))
    # type = video (field 2 = 1)
    inner.extend(_field_varint(2, 1))
    if duration and duration in DURATION_MAP:
        inner.extend(_field_varint(3, DURATION_MAP[duration]))

    outer = bytearray()
    if sort_by_views:
        outer.extend(_field_varint(1, 3))
    if inner:
        outer.extend(_field_bytes(2, bytes(inner)))
    return base64.b64encode(bytes(outer)).decode("ascii")


def _extract_text(obj: Any) -> str:
    if not obj:
        return ""
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        if "simpleText" in obj:
            return str(obj["simpleText"])
        if "content" in obj and isinstance(obj["content"], str):
            return obj["content"]
        if "runs" in obj and isinstance(obj["runs"], list):
            return "".join(str(r.get("text", "")) for r in obj["runs"] if isinstance(r, dict))
    return ""


def _parse_compact_number(text: str) -> int:
    if not text:
        return 0
    s = text.strip().replace(",", "").upper()
    # Handle Korean/Japanese units just in case
    m_ko = re.search(r"([\d.]+)\s*만", s)
    if m_ko:
        return int(float(m_ko.group(1)) * 10_000)
    m_ko2 = re.search(r"([\d.]+)\s*천", s)
    if m_ko2:
        return int(float(m_ko2.group(1)) * 1_000)
    m = re.search(r"([\d.]+)\s*([KMB])?", s)
    if not m:
        return 0
    num = float(m.group(1))
    suffix = m.group(2)
    mult = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}.get(suffix or "", 1)
    return int(num * mult)


def _parse_duration_s(text: str) -> float | None:
    if not text:
        return None
    parts = [p for p in text.strip().split(":") if p.isdigit()]
    if not parts:
        return None
    vals = [int(p) for p in parts]
    if len(vals) == 2:
        return float(vals[0] * 60 + vals[1])
    if len(vals) == 3:
        return float(vals[0] * 3600 + vals[1] * 60 + vals[2])
    return float(vals[0])


def _parse_relative_age_days(text: str) -> float | None:
    if not text:
        return None
    low = text.lower()
    m = re.search(r"(\d+)\s*(second|minute|hour|day|week|month|year)", low)
    if not m:
        return None
    n = int(m.group(1))
    unit = m.group(2)
    scale = {
        "second": 1 / 86400,
        "minute": 1 / 1440,
        "hour": 1 / 24,
        "day": 1.0,
        "week": 7.0,
        "month": 30.0,
        "year": 365.0,
    }[unit]
    return max(0.1, n * scale)


def _walk_renderers(node: Any, key: str, out: list[dict[str, Any]]) -> None:
    if isinstance(node, dict):
        if key in node and isinstance(node[key], dict):
            out.append(node[key])
        for v in node.values():
            _walk_renderers(v, key, out)
    elif isinstance(node, list):
        for v in node:
            _walk_renderers(v, key, out)


class YouTubeAdapter(BaseAdapter):
    platform = "youtube"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._sem = asyncio.Semaphore(4)
        self._baseline_cache: dict[str, ChannelBaseline] = {}

    def _web_context(self, hl: str = "en", gl: str = "US") -> dict[str, Any]:
        return {
            "client": {
                "clientName": "WEB",
                "clientVersion": WEB_CLIENT_VERSION,
                "hl": hl,
                "gl": gl,
            }
        }

    def _headers(self) -> dict[str, str]:
        return {
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
            ),
            "Content-Type": "application/json",
            "Origin": "https://www.youtube.com",
            "Referer": "https://www.youtube.com/",
            "x-youtube-client-name": "1",
            "x-youtube-client-version": WEB_CLIENT_VERSION,
        }

    async def _post_innertube(
        self, client: httpx.AsyncClient, endpoint: str, body: dict[str, Any]
    ) -> dict[str, Any]:
        async with self._sem:
            resp = await client.post(
                f"{INNERTUBE_BASE}/{endpoint}?prettyPrint=false",
                headers=self._headers(),
                json=body,
            )
            resp.raise_for_status()
            return resp.json()

    async def search(
        self,
        query: PlannedQuery,
        limit: int = 20,
        language: str = "en",
        region: str = "US",
        upload_window: str = "year",
    ) -> tuple[list[ContentItem], list[str]]:
        notes: list[str] = []
        items: list[ContentItem] = []

        duration_filter = None
        if query.content_format == "shorts":
            duration_filter = "short"
        elif query.content_format == "longform":
            duration_filter = "medium"

        params_b64 = encode_search_params(
            upload_window=upload_window if upload_window != "all" else "",
            duration=duration_filter,
            sort_by_views=False,
        )

        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            try:
                data = await self._post_innertube(
                    client,
                    "search",
                    {
                        "context": self._web_context(hl=language, gl=region),
                        "query": query.query,
                        "params": params_b64,
                    },
                )
            except Exception as exc:
                return [], [f"YouTube Innertube search failed for '{query.query}': {exc}"]

            # Parse videoRenderer & reelItemRenderer / shortsLockupViewModel
            renderers: list[dict[str, Any]] = []
            _walk_renderers(data, "videoRenderer", renderers)

            seen_ids: set[str] = set()
            for r in renderers:
                vid = r.get("videoId")
                if not vid or vid in seen_ids:
                    continue
                seen_ids.add(vid)

                title = _extract_text(r.get("title"))
                views_txt = _extract_text(r.get("viewCountText")) or _extract_text(
                    r.get("shortViewCountText")
                )
                views = _parse_compact_number(views_txt)
                dur_txt = _extract_text(r.get("lengthText"))
                dur_s = _parse_duration_s(dur_txt)
                pub_txt = _extract_text(r.get("publishedTimeText"))
                age_days = _parse_relative_age_days(pub_txt)

                owner_runs = (r.get("ownerText") or r.get("longBylineText") or {}).get("runs", [])
                author = owner_runs[0].get("text", "") if owner_runs else ""
                browse_ep = (
                    owner_runs[0].get("navigationEndpoint", {}).get("browseEndpoint", {})
                    if owner_runs
                    else {}
                )
                channel_id = browse_ep.get("browseId")
                canonical = browse_ep.get("canonicalBaseUrl")
                author_url = f"https://www.youtube.com{canonical}" if canonical else None

                thumbs = (r.get("thumbnail") or {}).get("thumbnails", [])
                thumb_url = thumbs[-1].get("url") if thumbs else f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"

                snippet = _extract_text(r.get("detailedMetadataSnippets", [{}])[0].get("snippetText")) if r.get("detailedMetadataSnippets") else ""
                nav_url = (
                    r.get("navigationEndpoint", {})
                    .get("commandMetadata", {})
                    .get("webCommandMetadata", {})
                    .get("url", "")
                )
                is_short = "/shorts/" in nav_url or (dur_s is not None and dur_s <= 65.0)
                url = (
                    f"https://www.youtube.com/shorts/{vid}"
                    if is_short
                    else f"https://www.youtube.com/watch?v={vid}"
                )

                items.append(
                    ContentItem(
                        id=f"yt:{vid}",
                        platform="youtube",
                        url=url,
                        title=title,
                        text=snippet,
                        author=author,
                        author_id=channel_id,
                        author_url=author_url,
                        published_at=pub_txt or None,
                        age_days=age_days,
                        duration_s=dur_s,
                        is_short=is_short,
                        has_video=True,
                        thumbnail_url=thumb_url,
                        views=views,
                        discovered_by_query=query.query,
                        discovered_angle=query.angle,
                        raw_extra={"video_id": vid},
                    )
                )
                if len(items) >= limit:
                    break

            # Also pick up Shorts lockups when searching Shorts or mixed
            if len(items) < limit:
                shorts_renderers: list[dict[str, Any]] = []
                _walk_renderers(data, "shortsLockupViewModel", shorts_renderers)
                for sr in shorts_renderers:
                    vid = (
                        sr.get("onTap", {})
                        .get("innertubeCommand", {})
                        .get("reelWatchEndpoint", {})
                        .get("videoId")
                    )
                    if not vid or vid in seen_ids:
                        continue
                    seen_ids.add(vid)
                    overlay = sr.get("overlayMetadata", {})
                    title = _extract_text(overlay.get("primaryText")) or sr.get("accessibilityText", "")
                    views = _parse_compact_number(_extract_text(overlay.get("secondaryText")))
                    items.append(
                        ContentItem(
                            id=f"yt:{vid}",
                            platform="youtube",
                            url=f"https://www.youtube.com/shorts/{vid}",
                            title=title[:200],
                            author="",
                            is_short=True,
                            has_video=True,
                            thumbnail_url=f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                            views=views,
                            discovered_by_query=query.query,
                            discovered_angle=query.angle,
                            raw_extra={"video_id": vid},
                        )
                    )
                    if len(items) >= limit:
                        break

            # Optional enrichment if user configured YOUTUBE_API_KEY
            if self.settings.youtube_api_key and items:
                try:
                    await self._enrich_with_data_api(client, items)
                except Exception as exc:
                    notes.append(f"YouTube Data API enrichment skipped: {exc}")

        return items, notes

    async def _enrich_with_data_api(
        self, client: httpx.AsyncClient, items: list[ContentItem]
    ) -> None:
        vids = [it.raw_extra.get("video_id") for it in items if it.raw_extra.get("video_id")]
        vids = [v for v in vids if v][:50]
        if not vids:
            return
        r = await client.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={
                "part": "statistics,snippet",
                "id": ",".join(vids),
                "key": self.settings.youtube_api_key,
            },
        )
        if r.status_code != 200:
            return
        by_id = {v["id"]: v for v in r.json().get("items", [])}
        channel_ids: set[str] = set()
        for it in items:
            vid = it.raw_extra.get("video_id")
            if vid in by_id:
                info = by_id[vid]
                stats = info.get("statistics", {})
                snip = info.get("snippet", {})
                it.views = int(stats.get("viewCount", it.views) or it.views)
                it.likes = int(stats.get("likeCount", 0) or 0)
                it.comments = int(stats.get("commentCount", 0) or 0)
                if not it.author_id and snip.get("channelId"):
                    it.author_id = snip["channelId"]
                if not it.author and snip.get("channelTitle"):
                    it.author = snip["channelTitle"]
                if snip.get("publishedAt"):
                    it.published_at = snip["publishedAt"]
                    try:
                        dt = datetime.fromisoformat(snip["publishedAt"].replace("Z", "+00:00"))
                        it.age_days = max(
                            0.1, (datetime.now(timezone.utc) - dt).total_seconds() / 86400
                        )
                    except Exception:
                        pass
                if it.author_id:
                    channel_ids.add(it.author_id)

        if channel_ids:
            cr = await client.get(
                "https://www.googleapis.com/youtube/v3/channels",
                params={
                    "part": "statistics",
                    "id": ",".join(list(channel_ids)[:50]),
                    "key": self.settings.youtube_api_key,
                },
            )
            if cr.status_code == 200:
                subs_by_ch = {
                    c["id"]: int(c.get("statistics", {}).get("subscriberCount", 0) or 0)
                    for c in cr.json().get("items", [])
                }
                for it in items:
                    if it.author_id in subs_by_ch and subs_by_ch[it.author_id] > 0:
                        it.author_followers = subs_by_ch[it.author_id]

    async def fetch_baseline(self, item: ContentItem) -> ChannelBaseline | None:
        """Fetch recent channel videos (Shorts vs Long-form separated) via keyless Innertube browse."""
        channel_id = item.author_id
        if not channel_id:
            return None
        tab = "shorts" if item.is_short else "videos"
        cache_key = f"{channel_id}:{tab}"
        if cache_key in self._baseline_cache:
            return self._baseline_cache[cache_key]

        async with httpx.AsyncClient(timeout=18.0, follow_redirects=True) as client:
            try:
                data = await self._post_innertube(
                    client,
                    "browse",
                    {
                        "context": self._web_context(),
                        "browseId": channel_id,
                        "params": TAB_PARAMS[tab],
                    },
                )
            except Exception:
                return None

            # Parse subscriber count from pageHeaderViewModel or c4TabbedHeaderRenderer
            followers: int | None = item.author_followers
            if followers is None:
                raw_str = str(data.get("header", ""))
                m_sub = re.search(r"([\d.,]+\s*[KMBkmb]?)\s*subscribers?", raw_str)
                if m_sub:
                    followers = _parse_compact_number(m_sub.group(1))

            views_samples: list[int] = []
            if tab == "shorts":
                shorts_nodes: list[dict[str, Any]] = []
                _walk_renderers(data, "shortsLockupViewModel", shorts_nodes)
                for sr in shorts_nodes[:30]:
                    v = _parse_compact_number(
                        _extract_text(sr.get("overlayMetadata", {}).get("secondaryText"))
                    )
                    if v > 0:
                        views_samples.append(v)
            else:
                # Modern YouTube uses videoRenderer inside richItemRenderer
                vid_nodes: list[dict[str, Any]] = []
                _walk_renderers(data, "videoRenderer", vid_nodes)
                for vr in vid_nodes[:30]:
                    v = _parse_compact_number(
                        _extract_text(vr.get("viewCountText"))
                        or _extract_text(vr.get("shortViewCountText"))
                    )
                    if v > 0:
                        views_samples.append(v)
                if not views_samples:
                    lockups: list[dict[str, Any]] = []
                    _walk_renderers(data, "lockupViewModel", lockups)
                    for lk in lockups[:30]:
                        meta_str = str(lk.get("metadata", ""))
                        mv = re.search(r"([\d.,]+\s*[KMBkmb]?)\s*views?", meta_str)
                        if mv:
                            views_samples.append(_parse_compact_number(mv.group(1)))

            if not views_samples:
                return None

            baseline = ChannelBaseline(
                entity_id=cache_key,
                platform="youtube",
                sample_size=len(views_samples),
                views_samples=views_samples,
                followers=followers if followers and followers > 0 else None,
                source=f"channel_{tab}_median",
            )
            self._baseline_cache[cache_key] = baseline
            return baseline

    async def resolve_url(self, url: str) -> ContentItem | None:
        m = re.search(r"(?:v=|youtu\.be/|/shorts/)([A-Za-z0-9_-]{11})", url)
        if not m:
            return None
        vid = m.group(1)
        is_short = "/shorts/" in url
        # Use oEmbed + Innertube player for fast metadata without yt-dlp overhead
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            title = f"YouTube Video {vid}"
            author = ""
            views = 0
            author_id = None
            duration_s = None
            try:
                data = await self._post_innertube(
                    client,
                    "player",
                    {
                        "context": self._web_context(),
                        "videoId": vid,
                    },
                )
                vd = data.get("videoDetails", {})
                title = vd.get("title", title)
                author = vd.get("author", "")
                author_id = vd.get("channelId")
                views = int(vd.get("viewCount", 0) or 0)
                duration_s = float(vd.get("lengthSeconds", 0) or 0) or None
                if duration_s and duration_s <= 65:
                    is_short = True
            except Exception:
                pass
        return ContentItem(
            id=f"yt:{vid}",
            platform="youtube",
            url=url,
            title=title,
            author=author,
            author_id=author_id,
            duration_s=duration_s,
            is_short=is_short,
            has_video=True,
            thumbnail_url=f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
            views=views,
            discovered_by_query="reference_url",
            discovered_angle="direct_niche",
            raw_extra={"video_id": vid},
        )

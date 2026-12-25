"""Direct X (Twitter) discovery adapter.

Supports three clean, legal, zero-burner-account tiers:
1. BYO `TWITTERAPI_IO_KEY` (fast, cheap native advanced search with follower counts & video URLs)
2. BYO `X_BEARER_TOKEN` (official X API v2 recent search)
3. Direct Keyless Discovery (web search for public x.com/twitter.com status URLs + FxTwitter/Syndication JSON hydration)
"""

from __future__ import annotations

import asyncio
import math
import re
from datetime import datetime, timezone
from urllib.parse import unquote

import httpx

from viral_pakuri.adapters.base import BaseAdapter
from viral_pakuri.config import Settings, get_settings
from viral_pakuri.models import ContentItem, PlannedQuery

STATUS_URL_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:x\.com|twitter\.com)/([A-Za-z0-9_]+)/status/(\d+)")
BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
)


def _syndication_token(tweet_id: str) -> str:
    val = (int(tweet_id) / 1e15) * math.pi
    chars = "0123456789abcdefghijklmnopqrstuvwxyz"
    n = int(val * 1_000_000)
    out = []
    while n > 0:
        n, r = divmod(n, 36)
        out.append(chars[r])
    return "".join(reversed(out)) or "0"


def _parse_created_at(raw: str | None) -> tuple[str | None, float | None]:
    if not raw:
        return None, None
    for fmt in ("%a %b %d %H:%M:%S %z %Y", "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            dt = datetime.strptime(raw, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            age = max(0.1, (datetime.now(timezone.utc) - dt).total_seconds() / 86400)
            return dt.isoformat(), age
        except Exception:
            continue
    return raw, None


class XAdapter(BaseAdapter):
    platform = "x"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._sem = asyncio.Semaphore(4)

    async def search(
        self,
        query: PlannedQuery,
        limit: int = 20,
        language: str = "en",
        region: str = "US",
        upload_window: str = "year",
    ) -> tuple[list[ContentItem], list[str]]:
        if self.settings.twitterapi_io_key:
            return await self._search_twitterapi_io(query, limit)
        if self.settings.x_bearer_token:
            return await self._search_official_v2(query, limit)
        return await self._search_keyless_web(query, limit)

    async def _search_twitterapi_io(
        self, query: PlannedQuery, limit: int
    ) -> tuple[list[ContentItem], list[str]]:
        notes: list[str] = []
        q = query.query
        if query.content_format in ("video", "shorts"):
            q = f"{q} filter:native_video"
        async with httpx.AsyncClient(timeout=20.0) as client:
            try:
                resp = await client.get(
                    "https://api.twitterapi.io/twitter/tweet/advanced_search",
                    headers={"X-API-Key": self.settings.twitterapi_io_key or ""},
                    params={"query": q, "queryType": "Top"},
                )
                resp.raise_for_status()
                tweets = resp.json().get("tweets", [])
            except Exception as exc:
                return [], [f"twitterapi.io search failed for '{query.query}': {exc}"]

            items: list[ContentItem] = []
            for tw in tweets[:limit]:
                tid = str(tw.get("id", ""))
                if not tid:
                    continue
                author_obj = tw.get("author", {}) or {}
                handle = author_obj.get("userName", "")
                followers = int(author_obj.get("followers", 0) or 0) or None
                text = str(tw.get("text", "")).strip()
                pub, age = _parse_created_at(tw.get("createdAt"))
                ext_media = (tw.get("extendedEntities") or {}).get("media", [])
                has_video = any(m.get("type") in ("video", "animated_gif") for m in ext_media)
                thumb = ext_media[0].get("media_url_https") if ext_media else None
                views = int(tw.get("viewCount", 0) or 0)
                likes = int(tw.get("likeCount", 0) or 0)
                if views == 0 and likes > 0:
                    views = likes * 40
                items.append(
                    ContentItem(
                        id=f"x:{tid}",
                        platform="x",
                        url=tw.get("url") or f"https://x.com/{handle or 'i'}/status/{tid}",
                        title=text.splitlines()[0][:140] if text else f"X Post {tid}",
                        text=text,
                        author=f"@{handle}" if handle else "",
                        author_id=str(author_obj.get("id") or handle),
                        author_url=f"https://x.com/{handle}" if handle else None,
                        author_followers=followers,
                        published_at=pub,
                        age_days=age,
                        has_video=has_video,
                        is_short=has_video,
                        thumbnail_url=thumb,
                        views=views,
                        likes=likes,
                        comments=int(tw.get("replyCount", 0) or 0),
                        shares=int(tw.get("retweetCount", 0) or 0)
                        + int(tw.get("quoteCount", 0) or 0),
                        discovered_by_query=query.query,
                        discovered_angle=query.angle,
                    )
                )
            return items, notes

    async def _search_official_v2(
        self, query: PlannedQuery, limit: int
    ) -> tuple[list[ContentItem], list[str]]:
        notes: list[str] = []
        q = f"({query.query}) -is:retweet"
        if query.content_format in ("video", "shorts"):
            q += " has:videos"
        async with httpx.AsyncClient(timeout=20.0) as client:
            try:
                resp = await client.get(
                    "https://api.x.com/2/tweets/search/recent",
                    headers={"Authorization": f"Bearer {self.settings.x_bearer_token}"},
                    params={
                        "query": q,
                        "max_results": max(10, min(limit, 50)),
                        "tweet.fields": "public_metrics,created_at,attachments",
                        "expansions": "author_id,attachments.media_keys",
                        "user.fields": "username,public_metrics",
                        "media.fields": "type,preview_image_url,duration_ms",
                    },
                )
                resp.raise_for_status()
                payload = resp.json()
            except Exception as exc:
                return [], [f"Official X API v2 failed for '{query.query}': {exc}"]

            users = {u["id"]: u for u in payload.get("includes", {}).get("users", [])}
            media_map = {m["media_key"]: m for m in payload.get("includes", {}).get("media", [])}
            items: list[ContentItem] = []
            for tw in payload.get("data", []):
                tid = str(tw["id"])
                u = users.get(tw.get("author_id", ""), {})
                handle = u.get("username", "")
                followers = (u.get("public_metrics") or {}).get("followers_count")
                pm = tw.get("public_metrics") or {}
                mkeys = (tw.get("attachments") or {}).get("media_keys", [])
                medias = [media_map[k] for k in mkeys if k in media_map]
                has_video = any(m.get("type") in ("video", "animated_gif") for m in medias)
                dur_ms = next((m.get("duration_ms") for m in medias if m.get("duration_ms")), None)
                thumb = next(
                    (m.get("preview_image_url") for m in medias if m.get("preview_image_url")),
                    None,
                )
                text = tw.get("text", "")
                pub, age = _parse_created_at(tw.get("created_at"))
                views = int(pm.get("impression_count", 0) or 0)
                likes = int(pm.get("like_count", 0) or 0)
                if views == 0 and likes > 0:
                    views = likes * 40
                items.append(
                    ContentItem(
                        id=f"x:{tid}",
                        platform="x",
                        url=f"https://x.com/{handle or 'i'}/status/{tid}",
                        title=text.splitlines()[0][:140] if text else f"X Post {tid}",
                        text=text,
                        author=f"@{handle}" if handle else "",
                        author_id=tw.get("author_id"),
                        author_url=f"https://x.com/{handle}" if handle else None,
                        author_followers=int(followers) if followers else None,
                        published_at=pub,
                        age_days=age,
                        duration_s=(dur_ms / 1000.0) if dur_ms else None,
                        has_video=has_video,
                        is_short=bool(has_video and (not dur_ms or dur_ms <= 65_000)),
                        thumbnail_url=thumb,
                        views=views,
                        likes=likes,
                        comments=int(pm.get("reply_count", 0) or 0),
                        shares=int(pm.get("retweet_count", 0) or 0)
                        + int(pm.get("quote_count", 0) or 0),
                        discovered_by_query=query.query,
                        discovered_angle=query.angle,
                    )
                )
            return items, notes

    async def _discover_status_urls(
        self, client: httpx.AsyncClient, query_str: str, limit: int
    ) -> list[tuple[str, str]]:
        """Discover public X status (handle, tweet_id) pairs via keyless web search."""
        headers = {"User-Agent": BROWSER_UA, "Accept-Language": "en-US,en;q=0.9"}
        found: list[tuple[str, str]] = []
        seen: set[str] = set()

        yahoo_queries = [
            f'"x.com" "status" {query_str}',
            f"twitter.com status {query_str}",
        ]
        for yq in yahoo_queries:
            if len(found) >= limit:
                break
            try:
                async with self._sem:
                    resp = await client.get(
                        "https://search.yahoo.com/search",
                        params={"p": yq},
                        headers=headers,
                    )
                if resp.status_code == 200:
                    txt = unquote(resp.text)
                    for handle, tid in STATUS_URL_RE.findall(txt):
                        if tid not in seen and handle.lower() not in ("i", "intent", "search", "share"):
                            seen.add(tid)
                            found.append((handle, tid))
                            if len(found) >= limit:
                                break
            except Exception:
                pass

        return found

    async def _hydrate_tweet_public(
        self,
        client: httpx.AsyncClient,
        handle: str,
        tweet_id: str,
        query: PlannedQuery,
    ) -> ContentItem | None:
        """Hydrate a public X post via FxTwitter public JSON API (fallback: X syndication CDN)."""
        async with self._sem:
            try:
                resp = await client.get(
                    f"https://api.fxtwitter.com/{handle}/status/{tweet_id}",
                    headers={"User-Agent": "viral-pakuri/0.1"},
                )
                if resp.status_code == 200:
                    tw = resp.json().get("tweet")
                    if tw:
                        author = tw.get("author", {}) or {}
                        screen_name = author.get("screen_name") or handle
                        followers = int(author.get("followers", 0) or 0) or None
                        text = str(tw.get("text", "")).strip()
                        pub, age = _parse_created_at(tw.get("created_at"))
                        media = tw.get("media") or {}
                        videos = media.get("videos") or []
                        photos = media.get("photos") or []
                        has_video = bool(videos)
                        duration_s = float(videos[0].get("duration", 0) or 0) if videos else None
                        video_url = videos[0].get("url") if videos else None
                        thumb = (
                            videos[0].get("thumbnail_url")
                            if videos
                            else (photos[0].get("url") if photos else None)
                        )
                        views = int(tw.get("views", 0) or 0)
                        likes = int(tw.get("likes", 0) or 0)
                        if views == 0 and likes > 0:
                            views = likes * 45
                        return ContentItem(
                            id=f"x:{tweet_id}",
                            platform="x",
                            url=f"https://x.com/{screen_name}/status/{tweet_id}",
                            title=text.splitlines()[0][:140] if text else f"X Post {tweet_id}",
                            text=text,
                            author=f"@{screen_name}",
                            author_id=str(author.get("id") or screen_name),
                            author_url=f"https://x.com/{screen_name}",
                            author_followers=followers,
                            published_at=pub,
                            age_days=age,
                            duration_s=duration_s or None,
                            is_short=bool(has_video and (not duration_s or duration_s <= 65)),
                            has_video=has_video,
                            thumbnail_url=thumb,
                            views=views,
                            likes=likes,
                            comments=int(tw.get("replies", 0) or 0),
                            shares=int(tw.get("retweets", 0) or 0),
                            discovered_by_query=query.query,
                            discovered_angle=query.angle,
                            raw_extra={"direct_video_url": video_url} if video_url else {},
                        )
            except Exception:
                pass

            try:
                token = _syndication_token(tweet_id)
                resp = await client.get(
                    "https://cdn.syndication.twimg.com/tweet-result",
                    params={"id": tweet_id, "lang": "en", "token": token},
                    headers={"User-Agent": BROWSER_UA},
                )
                if resp.status_code == 200:
                    tw = resp.json()
                    user = tw.get("user", {}) or {}
                    screen_name = user.get("screen_name") or handle
                    text = str(tw.get("text", "")).strip()
                    pub, age = _parse_created_at(tw.get("created_at"))
                    media = tw.get("mediaDetails") or []
                    has_video = any(m.get("type") == "video" for m in media)
                    likes = int(tw.get("favorite_count", 0) or 0)
                    return ContentItem(
                        id=f"x:{tweet_id}",
                        platform="x",
                        url=f"https://x.com/{screen_name}/status/{tweet_id}",
                        title=text.splitlines()[0][:140] if text else f"X Post {tweet_id}",
                        text=text,
                        author=f"@{screen_name}",
                        author_id=str(user.get("id_str") or screen_name),
                        author_url=f"https://x.com/{screen_name}",
                        published_at=pub,
                        age_days=age,
                        has_video=has_video,
                        is_short=has_video,
                        views=likes * 45,
                        likes=likes,
                        comments=int(tw.get("conversation_count", 0) or 0),
                        discovered_by_query=query.query,
                        discovered_angle=query.angle,
                    )
            except Exception:
                return None
        return None

    async def _search_keyless_web(
        self, query: PlannedQuery, limit: int
    ) -> tuple[list[ContentItem], list[str]]:
        notes = [
            "X adapter running in keyless public discovery mode (web index + FxTwitter/Syndication). "
            "Set TWITTERAPI_IO_KEY or X_BEARER_TOKEN for higher-volume native X search."
        ]
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            pairs = await self._discover_status_urls(client, query.query, limit=min(limit, 10))
            if not pairs:
                return [], notes
            tasks = [self._hydrate_tweet_public(client, h, tid, query) for h, tid in pairs]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            items = [r for r in results if isinstance(r, ContentItem)]
            return items, notes

    async def resolve_url(self, url: str) -> ContentItem | None:
        m = STATUS_URL_RE.search(url)
        if not m:
            return None
        handle, tid = m.group(1), m.group(2)
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            return await self._hydrate_tweet_public(
                client,
                handle,
                tid,
                PlannedQuery(platform="x", query="reference_url", angle="direct_niche"),
            )

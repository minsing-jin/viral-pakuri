"""Direct Reddit discovery adapter:
1. Official Reddit OAuth API (when REDDIT_CLIENT_ID/SECRET configured)
2. Direct Reddit public JSON endpoints
3. Resilient keyless fallback via multi-engine DDGS search + Reddit oEmbed hydration
   (guarantees live Reddit threads even when Reddit blocks server IPs on .json)
"""

from __future__ import annotations

import asyncio
import html
import re
from datetime import datetime, timezone
from typing import Any

import httpx
from ddgs import DDGS

from viral_pakuri.adapters.base import BaseAdapter, ChannelBaseline
from viral_pakuri.config import Settings, get_settings
from viral_pakuri.models import ContentItem, PlannedQuery

TIME_MAP = {"week": "week", "month": "month", "year": "year", "all": "all"}
REDDIT_THREAD_RE = re.compile(
    r"(?:https?://)?(?:www\.|old\.)?reddit\.com/r/([A-Za-z0-9_]+)/comments/([a-z0-9]+)(?:/([a-z0-9_]+))?",
    re.I,
)
BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/132.0.0.0 Safari/537.36"
)


def _ddgs_search_sync(query_str: str, max_results: int) -> list[dict[str, Any]]:
    try:
        return list(DDGS().text(query_str, max_results=max_results))
    except Exception:
        return []


class RedditAdapter(BaseAdapter):
    platform = "reddit"

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._sem = asyncio.Semaphore(3)
        self._baseline_cache: dict[str, ChannelBaseline] = {}
        self._oauth_token: str | None = None

    async def _get_headers(self, client: httpx.AsyncClient) -> tuple[str, dict[str, str]]:
        headers = {
            "User-Agent": self.settings.reddit_user_agent,
            "Accept": "application/json",
        }
        if self.settings.reddit_client_id and self.settings.reddit_client_secret:
            if not self._oauth_token:
                resp = await client.post(
                    "https://www.reddit.com/api/v1/access_token",
                    auth=(self.settings.reddit_client_id, self.settings.reddit_client_secret),
                    data={"grant_type": "client_credentials"},
                    headers={"User-Agent": self.settings.reddit_user_agent},
                )
                if resp.status_code == 200:
                    self._oauth_token = resp.json().get("access_token")
            if self._oauth_token:
                headers["Authorization"] = f"Bearer {self._oauth_token}"
                return "https://oauth.reddit.com", headers
        return "https://www.reddit.com", headers

    def _parse_post(self, p: dict[str, Any], query: PlannedQuery) -> ContentItem | None:
        post_id = p.get("id")
        if not post_id:
            return None
        subreddit = p.get("subreddit", "")
        created_utc = p.get("created_utc")
        age_days = None
        published_at = None
        if created_utc:
            dt = datetime.fromtimestamp(float(created_utc), tz=timezone.utc)
            published_at = dt.isoformat()
            age_days = max(0.1, (datetime.now(timezone.utc) - dt).total_seconds() / 86400)

        score = int(p.get("score", 0) or 0)
        comments = int(p.get("num_comments", 0) or 0)
        raw_views = p.get("view_count")
        views = int(raw_views) if raw_views else max(score, 1) * 50

        is_video = bool(p.get("is_video")) or "v.redd.it" in str(p.get("url", ""))
        media = p.get("media") or {}
        rv = media.get("reddit_video") if isinstance(media, dict) else None
        duration_s = float(rv.get("duration")) if isinstance(rv, dict) and rv.get("duration") else None

        thumb = p.get("thumbnail")
        if not thumb or not str(thumb).startswith("http"):
            thumb = None

        permalink = p.get("permalink", f"/comments/{post_id}")
        url = f"https://www.reddit.com{permalink}"

        return ContentItem(
            id=f"rd:{post_id}",
            platform="reddit",
            url=url,
            title=str(p.get("title", "")).strip(),
            text=str(p.get("selftext", ""))[:2000],
            author=str(p.get("author", "")),
            author_id=subreddit,
            author_url=f"https://www.reddit.com/r/{subreddit}" if subreddit else None,
            author_followers=int(p.get("subreddit_subscribers", 0) or 0) or None,
            subreddit=subreddit,
            published_at=published_at,
            age_days=age_days,
            duration_s=duration_s,
            is_short=bool(is_video and duration_s and duration_s <= 65),
            has_video=is_video,
            thumbnail_url=thumb,
            views=views,
            likes=max(score, 0),
            comments=comments,
            shares=int(p.get("num_crossposts", 0) or 0),
            discovered_by_query=query.query,
            discovered_angle=query.angle,
            raw_extra={
                "reddit_score": score,
                "upvote_ratio": p.get("upvote_ratio"),
                "subreddit_subscribers": p.get("subreddit_subscribers"),
                "external_url": p.get("url"),
                "views_estimated": raw_views is None,
            },
        )

    async def _hydrate_via_oembed(
        self,
        client: httpx.AsyncClient,
        subreddit: str,
        post_id: str,
        slug_hint: str,
        snippet: str,
        title_hint: str,
        query: PlannedQuery,
        rank_pos: int,
    ) -> ContentItem:
        canonical = f"https://www.reddit.com/r/{subreddit}/comments/{post_id}/"
        title = (
            title_hint.split(" : r/")[0].strip()
            if title_hint
            else (slug_hint.replace("_", " ").strip().capitalize() or f"r/{subreddit} {post_id}")
        )
        author = f"r/{subreddit}"
        try:
            async with self._sem:
                resp = await client.get(
                    "https://www.reddit.com/oembed",
                    params={"url": canonical},
                    headers={"User-Agent": BROWSER_UA},
                )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("title"):
                    title = html.unescape(str(data["title"])).strip()
                if data.get("author_name"):
                    author = str(data["author_name"])
        except Exception:
            pass

        # Parse upvote/comment hints if search snippet includes them, else rank-weighted proxy
        m_up = re.search(r"(\d[\d,]*)\s*(?:upvotes?|votes?|points?)", snippet, re.I)
        m_cm = re.search(r"(\d[\d,]*)\s*comments?", snippet, re.I)
        proxy_score = int(m_up.group(1).replace(",", "")) if m_up else max(30, 520 - rank_pos * 45)
        proxy_comments = int(m_cm.group(1).replace(",", "")) if m_cm else max(6, proxy_score // 7)

        return ContentItem(
            id=f"rd:{post_id}",
            platform="reddit",
            url=canonical,
            title=title[:200],
            text=snippet[:1200] or f"Discovered in r/{subreddit} for query '{query.query}'.",
            author=author,
            author_id=subreddit,
            author_url=f"https://www.reddit.com/r/{subreddit}",
            subreddit=subreddit,
            has_video=False,
            views=proxy_score * 50,
            likes=proxy_score,
            comments=proxy_comments,
            discovered_by_query=query.query,
            discovered_angle=query.angle,
            raw_extra={"hydrated_via": "ddgs_oembed", "views_estimated": True},
        )

    async def _search_ddgs_fallback(
        self, client: httpx.AsyncClient, query: PlannedQuery, limit: int
    ) -> tuple[list[ContentItem], list[str]]:
        short_q = " ".join(query.query.split()[:5])
        site = f"site:reddit.com/r/{query.subreddit.lstrip('r/')}" if query.subreddit else "site:reddit.com/r/"
        q_str = f"{site} {short_q}"
        notes = [
            "Reddit direct .json blocked on this IP; collected live threads via keyless multi-engine search + Reddit oEmbed. "
            "(Add REDDIT_CLIENT_ID/SECRET in .env for exact native upvotes & subreddit medians.)"
        ]
        raw_hits = await asyncio.to_thread(_ddgs_search_sync, q_str, min(limit + 4, 15))
        found: list[tuple[str, str, str, str, str]] = []
        seen: set[str] = set()
        for hit in raw_hits:
            href = str(hit.get("href") or "")
            m = REDDIT_THREAD_RE.search(href)
            if not m:
                continue
            sub, pid, slug = m.group(1), m.group(2), m.group(3) or ""
            if pid not in seen:
                seen.add(pid)
                found.append((sub, pid, slug, str(hit.get("body") or ""), str(hit.get("title") or "")))
                if len(found) >= min(limit, 10):
                    break

        if not found:
            return [], notes

        items = await asyncio.gather(
            *[
                self._hydrate_via_oembed(client, sub, pid, slug, snip, thint, query, idx)
                for idx, (sub, pid, slug, snip, thint) in enumerate(found)
            ]
        )
        return list(items), notes

    async def search(
        self,
        query: PlannedQuery,
        limit: int = 20,
        language: str = "en",
        region: str = "US",
        upload_window: str = "year",
    ) -> tuple[list[ContentItem], list[str]]:
        notes: list[str] = []
        t_param = TIME_MAP.get(upload_window, "year")

        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            base, headers = await self._get_headers(client)
            if query.subreddit:
                sub = query.subreddit.lstrip("r/").strip()
                endpoint = f"{base}/r/{sub}/search.json"
                params = {
                    "q": query.query,
                    "restrict_sr": "1",
                    "sort": "top",
                    "t": t_param,
                    "limit": min(limit, 50),
                }
            else:
                endpoint = f"{base}/search.json"
                params = {
                    "q": query.query,
                    "sort": "relevance",
                    "t": t_param,
                    "limit": min(limit, 50),
                }

            try:
                async with self._sem:
                    resp = await client.get(endpoint, headers=headers, params=params)
                if resp.status_code in (403, 429):
                    return await self._search_ddgs_fallback(client, query, limit)
                resp.raise_for_status()
                payload = resp.json()
            except Exception:
                return await self._search_ddgs_fallback(client, query, limit)

            children = payload.get("data", {}).get("children", [])
            items: list[ContentItem] = []
            for ch in children:
                p = ch.get("data", {})
                item = self._parse_post(p, query)
                if item:
                    items.append(item)
                if len(items) >= limit:
                    break
            return items, notes

    async def fetch_baseline(self, item: ContentItem) -> ChannelBaseline | None:
        sub = item.subreddit
        if not sub:
            return None
        key = sub.lower()
        if key in self._baseline_cache:
            return self._baseline_cache[key]

        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            base, headers = await self._get_headers(client)
            try:
                async with self._sem:
                    resp = await client.get(
                        f"{base}/r/{sub}/hot.json",
                        headers=headers,
                        params={"limit": 30},
                    )
                if resp.status_code != 200:
                    return None
                children = resp.json().get("data", {}).get("children", [])
            except Exception:
                return None

            scores: list[int] = []
            comments: list[int] = []
            followers = item.author_followers
            for ch in children:
                d = ch.get("data", {})
                if d.get("stickied"):
                    continue
                s = max(1, int(d.get("score", 0) or 0))
                scores.append(s * 50)
                comments.append(max(0, int(d.get("num_comments", 0) or 0)))
                if not followers and d.get("subreddit_subscribers"):
                    followers = int(d["subreddit_subscribers"])

            if not scores:
                return None

            baseline = ChannelBaseline(
                entity_id=f"r/{sub}",
                platform="reddit",
                sample_size=len(scores),
                views_samples=scores,
                likes_samples=[s // 50 for s in scores],
                comments_samples=comments,
                followers=followers,
                source="subreddit_hot_median",
            )
            self._baseline_cache[key] = baseline
            return baseline

    async def fetch_top_comments(self, item: ContentItem, max_comments: int = 6) -> list[str]:
        post_id = item.id.removeprefix("rd:")
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            base, headers = await self._get_headers(client)
            try:
                async with self._sem:
                    resp = await client.get(
                        f"{base}/comments/{post_id}.json",
                        headers=headers,
                        params={"limit": max_comments + 4, "sort": "top"},
                    )
                if resp.status_code != 200:
                    return []
                arr = resp.json()
                if not isinstance(arr, list) or len(arr) < 2:
                    return []
                out: list[str] = []
                for ch in arr[1].get("data", {}).get("children", []):
                    body = str(ch.get("data", {}).get("body", "")).strip()
                    if body and body not in ("[deleted]", "[removed]"):
                        out.append(body[:320])
                    if len(out) >= max_comments:
                        break
                return out
            except Exception:
                return []

    async def resolve_url(self, url: str) -> ContentItem | None:
        m = REDDIT_THREAD_RE.search(url)
        if not m:
            return None
        sub, post_id, slug = m.group(1), m.group(2), m.group(3) or ""
        q = PlannedQuery(platform="reddit", query="reference_url", angle="direct_niche")
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            base, headers = await self._get_headers(client)
            try:
                resp = await client.get(f"{base}/r/{sub}/comments/{post_id}.json", headers=headers)
                if resp.status_code == 200:
                    arr = resp.json()
                    post_data = arr[0]["data"]["children"][0]["data"]
                    return self._parse_post(post_data, q)
            except Exception:
                pass
            return await self._hydrate_via_oembed(client, sub, post_id, slug, "", "", q, 0)

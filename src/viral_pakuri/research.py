"""User-tailored multi-round deep research engine across YouTube, Reddit, and X."""

from __future__ import annotations

import asyncio
import re
from collections import Counter
from typing import Any

from viral_pakuri.adapters import ChannelBaseline, RedditAdapter, TikTokAdapter, XAdapter, YouTubeAdapter
from viral_pakuri.config import Settings, get_settings
from viral_pakuri.llm import LLMClient
from viral_pakuri.models import (
    ContentItem,
    PlannedQuery,
    ResearchBrief,
    ResearchPlan,
    ResearchRun,
)
from viral_pakuri.outliers import score_items
from viral_pakuri.storage import WorkspaceStore, make_id

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "your", "you", "are", "how",
    "why", "what", "when", "into", "about", "our", "out", "use", "using", "best", "new",
    "make", "built", "build", "tool", "app", "video", "short", "shorts", "viral",
}


def _extract_key_terms(text: str, max_terms: int = 8) -> list[str]:
    tokens = re.findall(r"[A-Za-z0-9가-힣ぁ-んァ-ヶ一-龥]{2,}", text.lower())
    filtered = [t for t in tokens if t not in STOPWORDS and not t.isdigit()]
    counts = Counter(filtered)
    return [w for w, _ in counts.most_common(max_terms)]


class DeepResearchEngine:
    """Orchestrates intent decomposition -> multi-platform direct search -> baseline outlier math -> Round-2 snowballing."""

    def __init__(
        self,
        settings: Settings | None = None,
        store: WorkspaceStore | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.store = store or WorkspaceStore(self.settings.resolve_workspace())
        self.llm = LLMClient(self.settings)
        self.adapters = {
            "youtube": YouTubeAdapter(self.settings),
            "reddit": RedditAdapter(self.settings),
            "x": XAdapter(self.settings),
            "tiktok": TikTokAdapter(self.settings),
        }

    async def plan_research(self, brief: ResearchBrief) -> ResearchPlan:
        """Decompose user's promotional intent into multi-angle queries across platforms."""
        if self.llm.available:
            try:
                return await self._plan_with_llm(brief)
            except Exception:
                pass
        return self._plan_heuristic(brief)

    async def _plan_with_llm(self, brief: ResearchBrief) -> ResearchPlan:
        system = (
            "You are a world-class viral creative strategist and growth researcher. "
            "Given a product promotion brief, design a sharp, multi-angle deep research plan "
            "across the requested platforms to find BOTH proven top-performing promo/viral content "
            "AND under-the-radar low-follower statistical outliers whose hooks, pacing, framing, "
            "and aesthetic can be reverse-engineered ('pakuri').\n"
            "Return JSON with keys:\n"
            "- intent_thesis (string)\n"
            "- audience_pains (list of 4-6 concise pain points)\n"
            "- visual_angles (list of 4-6 concrete visual/hook formats to hunt)\n"
            "- target_subreddits (list of 3-5 real subreddit names without r/)\n"
            "- queries: list of objects {platform: youtube|reddit|x|tiktok, query, angle: direct_niche|adjacent_viral|pain_point|aesthetic_format, rationale, subreddit (nullable), content_format: shorts|longform|video|post|all}\n"
            "Generate 3-4 distinct, non-redundant queries per requested platform. Keep search queries natural and high-recall (2-6 words each, no complex boolean spam)."
        )
        user = brief.model_dump_json(indent=2)
        data = await self.llm.complete_json(system=system, user=user, temperature=0.35)

        queries: list[PlannedQuery] = []
        for q in data.get("queries", []):
            plat = q.get("platform")
            if plat not in brief.platforms:
                continue
            angle = q.get("angle", "direct_niche")
            if angle not in (
                "direct_niche",
                "adjacent_viral",
                "pain_point",
                "aesthetic_format",
                "snowball",
            ):
                angle = "direct_niche"
            cf = q.get("content_format", brief.content_format)
            if cf not in ("shorts", "longform", "video", "post", "thread", "all"):
                cf = brief.content_format
            q_str = str(q.get("query", "")).strip()
            if not q_str:
                continue
            queries.append(
                PlannedQuery(
                    platform=plat,
                    query=q_str,
                    angle=angle,
                    rationale=str(q.get("rationale", "")),
                    subreddit=(str(q["subreddit"]).lstrip("r/") if q.get("subreddit") else None),
                    content_format=cf,
                )
            )

        if not queries:
            return self._plan_heuristic(brief)

        if "tiktok" in brief.platforms:
            queries.append(
                PlannedQuery(
                    platform="tiktok",
                    query=f"{short_core} demo",
                    angle="aesthetic_format",
                    rationale="Find short-form viral pacing and visual hooks on TikTok",
                    content_format="shorts",
                )
            )

        return ResearchPlan(
            intent_thesis=str(data.get("intent_thesis", brief.product_summary)),
            audience_pains=[str(x) for x in data.get("audience_pains", [])][:6],
            visual_angles=[str(x) for x in data.get("visual_angles", [])][:6],
            target_subreddits=[str(x).lstrip("r/") for x in data.get("target_subreddits", [])][:6],
            queries=queries,
        )

    def _plan_heuristic(self, brief: ResearchBrief) -> ResearchPlan:
        # Exclude brand tokens from seed terms so unreleased product names never pollute search queries
        brand_tokens = set(re.findall(r"[a-z0-9]+", brief.product_name.lower()))
        raw_terms = brief.keywords or _extract_key_terms(
            f"{brief.product_summary} {brief.target_audience} {brief.promo_goal}", max_terms=10
        )
        seed_terms = [t for t in raw_terms if t.lower() not in brand_tokens][:6]
        core = " ".join(seed_terms[:3]) or "product launch demo"
        short_core = " ".join(seed_terms[:2]) or "launch video"

        queries: list[PlannedQuery] = []
        if "youtube" in brief.platforms:
            queries.extend(
                [
                    PlannedQuery(
                        platform="youtube",
                        query=f"{core} product launch video",
                        angle="direct_niche",
                        rationale="Find direct category launch/promo videos",
                        content_format=brief.content_format,
                    ),
                    PlannedQuery(
                        platform="youtube",
                        query=f"{short_core} demo hook",
                        angle="aesthetic_format",
                        rationale="Find punchy demo & visual storytelling formats",
                        content_format="shorts" if brief.content_format == "all" else brief.content_format,
                    ),
                    PlannedQuery(
                        platform="youtube",
                        query=f"{core} workflow review",
                        angle="adjacent_viral",
                        rationale="Find creator-led breakout videos with organic traction",
                        content_format=brief.content_format,
                    ),
                ]
            )
        if "reddit" in brief.platforms:
            queries.extend(
                [
                    PlannedQuery(
                        platform="reddit",
                        query=core,
                        angle="pain_point",
                        rationale="Uncover organic audience discussions and frustrations",
                    ),
                    PlannedQuery(
                        platform="reddit",
                        query=f"{short_core} launch feedback",
                        angle="direct_niche",
                        rationale="Find high-upvote launch posts and storytelling angles",
                    ),
                    PlannedQuery(
                        platform="reddit",
                        query=f"best {short_core} alternative",
                        angle="adjacent_viral",
                        rationale="Find comparison pain points for contrarian hooks",
                    ),
                ]
            )
        if "x" in brief.platforms:
            queries.extend(
                [
                    PlannedQuery(
                        platform="x",
                        query=f"{core} launch demo",
                        angle="direct_niche",
                        rationale="Find viral launch demo posts on X",
                        content_format="video",
                    ),
                    PlannedQuery(
                        platform="x",
                        query=f"{short_core} built",
                        angle="adjacent_viral",
                        rationale="Find indie build-in-public breakout threads",
                    ),
                ]
            )

        return ResearchPlan(
            intent_thesis=f"Find high-lift promo formats and pain-point hooks for {brief.product_name} targeting {brief.target_audience}.",
            audience_pains=[f"Friction around {t}" for t in seed_terms[:4]],
            visual_angles=[
                "0-3s visual pattern interrupt + immediate product outcome",
                "Split-screen before/after transformation",
                "Talking-head authority + fast screen-capture B-roll cuts",
            ],
            target_subreddits=[],
            queries=queries,
        )

    async def _run_queries(
        self,
        queries: list[PlannedQuery],
        brief: ResearchBrief,
        round_num: int,
    ) -> tuple[list[ContentItem], list[str]]:
        per_q_limit = max(6, brief.max_results_per_platform // max(1, len(queries) // len(brief.platforms) or 1))
        tasks = [
            self.adapters[q.platform].search(
                query=q,
                limit=per_q_limit,
                language=brief.language,
                region=brief.region,
                upload_window=brief.upload_window,
            )
            for q in queries
            if q.platform in self.adapters
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        items: list[ContentItem] = []
        notes: list[str] = []
        for res in results:
            if isinstance(res, Exception):
                notes.append(f"Adapter error in round {round_num}: {res}")
                continue
            q_items, q_notes = res
            for it in q_items:
                it.discovered_round = round_num
            items.extend(q_items)
            notes.extend(q_notes)
        return items, notes

    async def _resolve_seed_urls(self, urls: list[str]) -> list[ContentItem]:
        tasks = []
        for url in urls:
            low = url.lower()
            if "youtube.com" in low or "youtu.be" in low:
                tasks.append(self.adapters["youtube"].resolve_url(url))
            elif "reddit.com" in low:
                tasks.append(self.adapters["reddit"].resolve_url(url))
            elif "x.com" in low or "twitter.com" in low:
                tasks.append(self.adapters["x"].resolve_url(url))
            elif "tiktok.com" in low:
                tasks.append(self.adapters["tiktok"].resolve_url(url))
        if not tasks:
            return []
        res = await asyncio.gather(*tasks, return_exceptions=True)
        return [r for r in res if isinstance(r, ContentItem)]

    async def _hydrate_baselines(
        self, items: list[ContentItem], max_per_platform: int = 12
    ) -> dict[str, ChannelBaseline]:
        """Fetch real channel/subreddit recent-post medians for top candidates."""
        baselines: dict[str, ChannelBaseline] = {}
        candidates: list[ContentItem] = []
        for plat in ("youtube", "reddit"):
            plat_items = sorted(
                [it for it in items if it.platform == plat],
                key=lambda x: x.views,
                reverse=True,
            )
            # Mix top viewed + mid-tier so small-channel outliers also get true channel baselines
            selected = plat_items[: max_per_platform // 2] + plat_items[
                len(plat_items) // 3 : len(plat_items) // 3 + max_per_platform // 2
            ]
            seen_entities: set[str] = set()
            for it in selected:
                ent = f"{it.platform}:{it.author_id}:{it.is_short}"
                if it.author_id and ent not in seen_entities:
                    seen_entities.add(ent)
                    candidates.append(it)

        async def _fetch(it: ContentItem) -> tuple[str, ChannelBaseline | None]:
            bl = await self.adapters[it.platform].fetch_baseline(it)
            return it.id, bl

        results = await asyncio.gather(*[_fetch(c) for c in candidates], return_exceptions=True)
        entity_map: dict[tuple[str, str | None, bool], ChannelBaseline] = {}
        for r in results:
            if isinstance(r, tuple) and r[1] is not None:
                cid, bl = r
                baselines[cid] = bl
                src_item = next((x for x in candidates if x.id == cid), None)
                if src_item:
                    entity_map[(src_item.platform, src_item.author_id, src_item.is_short)] = bl

        # Propagate cached entity baselines to all items sharing that channel/subreddit
        for it in items:
            if it.id not in baselines:
                key = (it.platform, it.author_id, it.is_short)
                if key in entity_map:
                    baselines[it.id] = entity_map[key]

        return baselines

    async def _plan_snowball_queries(
        self,
        brief: ResearchBrief,
        plan: ResearchPlan,
        round1_items: list[ContentItem],
    ) -> list[PlannedQuery]:
        """Generate Round 2 follow-up queries from Round 1 breakout signals and audience phrases."""
        if not round1_items:
            return []

        top_titles = [
            f"[{it.platform} | {it.metrics.outlier_ratio:.1f}x | {it.views}v] {it.title}"
            for it in round1_items[:18]
        ]
        top_subs = Counter([it.subreddit for it in round1_items if it.subreddit]).most_common(4)

        if self.llm.available:
            try:
                system = (
                    "You are running Round 2 of a viral content deep research sweep. "
                    "Inspect Round 1 findings (especially outliers and audience pain threads) and produce "
                    "3-5 surgical snowball queries to dig deeper into winning hook formats, breakout sub-niches, "
                    "or cross-pollinate Reddit pain phrases onto YouTube/X.\n"
                    "Return JSON: {queries: [{platform, query, angle: 'snowball', rationale, subreddit (nullable), content_format}]}"
                )
                user = (
                    f"Brief: {brief.product_name} — {brief.product_summary}\n"
                    f"Promo Goal: {brief.promo_goal}\n"
                    f"Requested Platforms: {brief.platforms}\n"
                    f"Active Subreddits Seen: {[s for s, _ in top_subs]}\n"
                    f"Round 1 Top Signals:\n" + "\n".join(top_titles)
                )
                data = await self.llm.complete_json(system=system, user=user, temperature=0.35)
                out: list[PlannedQuery] = []
                seen_q = {q.query.lower() for q in plan.queries}
                for q in data.get("queries", []):
                    plat = q.get("platform")
                    q_str = str(q.get("query", "")).strip()
                    if plat in brief.platforms and q_str and q_str.lower() not in seen_q:
                        seen_q.add(q_str.lower())
                        out.append(
                            PlannedQuery(
                                platform=plat,
                                query=q_str,
                                angle="snowball",
                                rationale=str(q.get("rationale", "")),
                                subreddit=(
                                    str(q["subreddit"]).lstrip("r/") if q.get("subreddit") else None
                                ),
                                content_format=q.get("content_format", brief.content_format)
                                if q.get("content_format")
                                in ("shorts", "longform", "video", "post", "thread", "all")
                                else brief.content_format,
                            )
                        )
                if out:
                    return out[:5]
            except Exception:
                pass

        # Deterministic snowball fallback: extract recurring winning terms from top Round 1 titles
        win_terms = _extract_key_terms(" ".join(it.title for it in round1_items[:12]), max_terms=4)
        out: list[PlannedQuery] = []
        if win_terms and "youtube" in brief.platforms:
            out.append(
                PlannedQuery(
                    platform="youtube",
                    query=f"{win_terms[0]} {win_terms[1] if len(win_terms) > 1 else ''} breakdown".strip(),
                    angle="snowball",
                    rationale="Snowballing top Round 1 breakout vocabulary on YouTube",
                    content_format="shorts" if brief.content_format == "all" else brief.content_format,
                )
            )
        if top_subs and "reddit" in brief.platforms:
            sub = top_subs[0][0]
            out.append(
                PlannedQuery(
                    platform="reddit",
                    query=win_terms[0] if win_terms else brief.product_name,
                    subreddit=sub,
                    angle="snowball",
                    rationale=f"Deepening inside highest-signal subreddit r/{sub}",
                )
            )
        return out

    async def _score_intent_fit(
        self, brief: ResearchBrief, items: list[ContentItem]
    ) -> None:
        """Score how well each discovered item matches the user's promotional intent & aesthetic."""
        brief_terms = set(
            _extract_key_terms(
                f"{brief.product_name} {brief.product_summary} {brief.target_audience} "
                f"{brief.promo_goal} {brief.tone_and_aesthetic} {' '.join(brief.keywords)}",
                max_terms=20,
            )
        )
        # Baseline lexical fit for all items first
        for it in items:
            item_terms = set(_extract_key_terms(f"{it.title} {it.text[:400]}", max_terms=25))
            overlap = len(brief_terms & item_terms)
            base_score = min(92.0, 38.0 + overlap * 12.0 + (8.0 if it.has_video else 0.0))
            it.intent_fit_score = round(base_score, 1)
            if overlap > 0:
                matched = sorted(brief_terms & item_terms)[:4]
                it.intent_fit_reason = f"Matches intent terms: {', '.join(matched)}"
            else:
                it.intent_fit_reason = f"Discovered via {it.discovered_angle} angle"

        if not self.llm.available or not items:
            return

        # LLM semantic intent-fit scoring on top 35 candidates (by viral score / views)
        shortlist = sorted(
            items,
            key=lambda x: (x.metrics.viral_score, x.views),
            reverse=True,
        )[:35]
        compact = [
            {
                "id": it.id,
                "platform": it.platform,
                "title": it.title[:140],
                "snippet": it.text[:220],
                "views": it.views,
                "ratio": it.metrics.outlier_ratio,
                "has_video": it.has_video,
            }
            for it in shortlist
        ]
        system = (
            "Score each content item 0-100 on `intent_fit` for how valuable it is to reverse-engineer ('pakuri') "
            "for the user's promotion brief (hook transferability, audience alignment, visual/storytelling value). "
            "Return JSON: {scores: [{id, score, reason}], executive_synthesis: string (3-5 crisp bullet insights across platforms)}"
        )
        user = (
            f"Brief:\n{brief.model_dump_json(indent=2)}\n\n"
            f"Candidates:\n{compact}"
        )
        try:
            data = await self.llm.complete_json(system=system, user=user, temperature=0.2)
            by_id = {it.id: it for it in shortlist}
            for row in data.get("scores", []):
                cid = row.get("id")
                if cid in by_id:
                    by_id[cid].intent_fit_score = float(max(0, min(100, row.get("score", 50))))
                    by_id[cid].intent_fit_reason = str(row.get("reason", ""))[:180]
            self._last_synthesis = str(data.get("executive_synthesis", ""))
        except Exception:
            self._last_synthesis = ""

    async def run(self, brief: ResearchBrief) -> ResearchRun:
        self._last_synthesis = ""
        plan = await self.plan_research(brief)

        # Round 1 direct discovery + seed URL resolution in parallel
        r1_task = self._run_queries(plan.queries, brief, round_num=1)
        seed_task = self._resolve_seed_urls(brief.reference_urls)
        (r1_items, notes), seed_items = await asyncio.gather(r1_task, seed_task)

        # Deduplicate by item id
        dedup: dict[str, ContentItem] = {}
        for it in seed_items + r1_items:
            if it.id not in dedup or it.views > dedup[it.id].views:
                dedup[it.id] = it
        all_items = list(dedup.values())

        # Hydrate baselines & score Round 1
        baselines = await self._hydrate_baselines(all_items)
        all_items, _, _ = score_items(all_items, baselines)

        # Round 2 snowball deepening
        snowball_queries: list[PlannedQuery] = []
        if brief.deep_rounds >= 2 and all_items:
            snowball_queries = await self._plan_snowball_queries(brief, plan, all_items)
            if snowball_queries:
                r2_items, r2_notes = await self._run_queries(snowball_queries, brief, round_num=2)
                notes.extend(r2_notes)
                new_items = [it for it in r2_items if it.id not in dedup]
                for it in new_items:
                    dedup[it.id] = it
                all_items = list(dedup.values())
                if new_items:
                    extra_bl = await self._hydrate_baselines(new_items, max_per_platform=6)
                    baselines.update(extra_bl)

        # Fetch top comments on top 4 Reddit items for pain-point / hook language mining
        reddit_adapter: RedditAdapter = self.adapters["reddit"]  # type: ignore[assignment]
        top_reddit = sorted(
            [it for it in all_items if it.platform == "reddit"],
            key=lambda x: x.likes,
            reverse=True,
        )[:4]
        if top_reddit:
            comment_lists = await asyncio.gather(
                *[reddit_adapter.fetch_top_comments(it) for it in top_reddit],
                return_exceptions=True,
            )
            for it, cl in zip(top_reddit, comment_lists):
                if isinstance(cl, list):
                    it.top_comments = cl

        # Score statistical outliers first so intent scorer sees real outlier ratios, then final combined re-score
        all_items, _, _ = score_items(all_items, baselines)
        await self._score_intent_fit(brief, all_items)
        all_items, outliers, top_performers = score_items(all_items, baselines)

        platform_counts = dict(Counter(it.platform for it in all_items))
        synthesis = self._last_synthesis or (
            f"Discovered {len(all_items)} items across {platform_counts}. "
            f"Flagged {len(outliers)} statistical outliers and {len(top_performers)} top performers."
        )

        run_obj = ResearchRun(
            run_id=make_id("res", brief.product_name),
            brief=brief,
            plan=plan,
            snowball_queries=snowball_queries,
            items=all_items,
            outliers=outliers,
            top_performers=top_performers,
            platform_counts=platform_counts,
            adapter_notes=list(dict.fromkeys(notes)),
            synthesis_summary=synthesis,
        )
        self.store.save_research(run_obj)
        return run_obj

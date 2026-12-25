"""Multi-signal statistical outlier and top-performer scoring engine.

Combines proven formulas from:
- OpenOutlier: separate Shorts/long-form medians & Viral Score = clamp(0, 100, 50 + 25*log2(ratio))
- Hookami: 3-signal rolling-median multipliers (views, likes, comments)
- Viriax: dual statistical gate (ratio >= 3.0 AND modified z-score >= 3.5) + replicability filter
"""

from __future__ import annotations

import math
import re
from statistics import median

from viral_pakuri.adapters.base import ChannelBaseline
from viral_pakuri.models import ContentItem, OutlierMetrics

NON_REPLICABLE_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("giveaway_or_sweepstake", re.compile(r"\b(giveaway|sweepstakes?|win a free|giving away)\b", re.I)),
    ("breaking_news_event", re.compile(r"\b(breaking news|just announced|leak(ed)?|press conference|election)\b", re.I)),
    ("drama_or_beef", re.compile(r"\b(exposed|cancelled|apology video|drama|lawsuit|fired)\b", re.I)),
    ("celebrity_collab", re.compile(r"\b(mrbeast|elon musk|taylor swift|ft\.|feat\.)\b", re.I)),
]


def _mad(values: list[float], med: float) -> float:
    if len(values) < 2:
        return 0.0
    deviations = [abs(v - med) for v in values]
    return float(median(deviations))


def compute_modified_z(value: float, samples: list[float]) -> float:
    """Modified z-score using MAD: 0.6745 * (x - median) / MAD."""
    if not samples:
        return 0.0
    med = float(median(samples))
    mad = _mad(samples, med)
    if mad <= 1e-6:
        # Fallback to IQR-like spread if MAD is zero (e.g., clustered small integers)
        sorted_s = sorted(samples)
        q1 = sorted_s[len(sorted_s) // 4]
        q3 = sorted_s[(3 * len(sorted_s)) // 4]
        spread = max(q3 - q1, med * 0.25, 1.0)
        return round((value - med) / spread, 3)
    return round(0.6745 * (value - med) / mad, 3)


def compute_viral_score(ratio: float) -> float:
    """OpenOutlier normalized 0..100 viral score."""
    safe_ratio = max(ratio, 0.01)
    score = 50.0 + 25.0 * math.log2(safe_ratio)
    return round(max(0.0, min(100.0, score)), 2)


def evaluate_replicability(item: ContentItem) -> tuple[float, list[str]]:
    """Flag unrepeatable spikes (giveaways, breaking news, celebrity drama) that hurt pakuri."""
    text = f"{item.title} {item.text[:300]}"
    flags: list[str] = []
    penalty = 0.0
    for label, pat in NON_REPLICABLE_PATTERNS:
        if pat.search(text):
            flags.append(label)
            penalty += 22.0
    return max(20.0, 100.0 - penalty), flags


def score_items(
    items: list[ContentItem],
    baselines: dict[str, ChannelBaseline] | None = None,
) -> tuple[list[ContentItem], list[ContentItem], list[ContentItem]]:
    """Score all items for outlier lift, top performance, and combined ranking.

    Returns (all_scored_items, outliers_sorted, top_performers_sorted).
    """
    if not items:
        return [], [], []

    baselines = baselines or {}

    # Build cohort baselines grouped by (platform, is_short) so Shorts aren't compared to long-form
    cohorts: dict[tuple[str, bool], list[ContentItem]] = {}
    for it in items:
        cohorts.setdefault((it.platform, it.is_short), []).append(it)

    cohort_views: dict[tuple[str, bool], list[float]] = {
        k: [float(max(1, x.views)) for x in v] for k, v in cohorts.items()
    }
    cohort_likes: dict[tuple[str, bool], list[float]] = {
        k: [float(x.likes) for x in v if x.likes > 0] for k, v in cohorts.items()
    }
    cohort_comments: dict[tuple[str, bool], list[float]] = {
        k: [float(x.comments) for x in v if x.comments > 0] for k, v in cohorts.items()
    }

    # Top-performer threshold per platform: top 25% by views/engagement within each platform
    platform_top_cutoff: dict[str, int] = {}
    for plat in {it.platform for it in items}:
        plat_views = sorted([it.views for it in items if it.platform == plat], reverse=True)
        idx = max(0, min(len(plat_views) - 1, max(2, len(plat_views) // 4) - 1))
        platform_top_cutoff[plat] = plat_views[idx] if plat_views else 0

    for it in items:
        ckey = (it.platform, it.is_short)
        bl = baselines.get(it.id)

        if bl and bl.views_samples:
            v_samples = [float(max(1, v)) for v in bl.views_samples]
            l_samples = [float(v) for v in bl.likes_samples if v > 0]
            c_samples = [float(v) for v in bl.comments_samples if v > 0]
            bl_source = bl.source
            if bl.followers and not it.author_followers:
                it.author_followers = bl.followers
        else:
            v_samples = cohort_views.get(ckey, [float(max(1, it.views))])
            l_samples = cohort_likes.get(ckey, [])
            c_samples = cohort_comments.get(ckey, [])
            bl_source = f"cohort_{it.platform}_{'short' if it.is_short else 'std'}_median"

        med_views = max(1.0, float(median(v_samples)))
        ratio = round(max(1, it.views) / med_views, 3)

        likes_ratio = None
        med_likes = None
        if l_samples and it.likes > 0:
            med_likes = max(1.0, float(median(l_samples)))
            likes_ratio = round(it.likes / med_likes, 3)

        comments_ratio = None
        med_comments = None
        if c_samples and it.comments > 0:
            med_comments = max(1.0, float(median(c_samples)))
            comments_ratio = round(it.comments / med_comments, 3)

        follower_leverage = None
        if it.author_followers and it.author_followers > 0:
            follower_leverage = round(it.views / float(it.author_followers), 3)

        age = it.age_days if (it.age_days and it.age_days > 0) else 30.0
        vpd = round(it.views / age, 2)
        eng_rate = round((it.likes + it.comments * 2 + it.shares * 3) / max(1, it.views), 5)

        viral_score = compute_viral_score(ratio)
        mod_z = compute_modified_z(float(it.views), v_samples)
        rep_score, rep_flags = evaluate_replicability(it)

        # Statistical outlier detection:
        # 1) Viriax dual gate: ratio >= 3.0 AND mod_z >= 3.5
        # 2) Strong low-follower breakout: ratio >= 2.0 AND follower_leverage >= 2.5
        # 3) Clean channel breakout with real baseline: ratio >= 2.5 on channel/subreddit median
        has_entity_baseline = bl is not None and bl.sample_size >= 5
        is_outlier = bool(
            (ratio >= 3.0 and mod_z >= 3.5)
            or (ratio >= 2.0 and (follower_leverage is not None and follower_leverage >= 2.5))
            or (has_entity_baseline and ratio >= 2.5)
            or (ratio >= 4.0)
        )
        is_top = bool(it.views >= max(1, platform_top_cutoff.get(it.platform, 0)))

        if is_outlier and is_top:
            bucket = "both"
        elif is_outlier:
            bucket = "outlier"
        elif is_top:
            bucket = "top_performer"
        else:
            bucket = "baseline"

        it.metrics = OutlierMetrics(
            baseline_views=round(med_views, 2),
            baseline_likes=round(med_likes, 2) if med_likes is not None else None,
            baseline_comments=round(med_comments, 2) if med_comments is not None else None,
            baseline_sample_size=len(v_samples),
            baseline_source=bl_source,
            outlier_ratio=ratio,
            likes_ratio=likes_ratio,
            comments_ratio=comments_ratio,
            follower_leverage=follower_leverage,
            views_per_day=vpd,
            engagement_rate=eng_rate,
            viral_score=viral_score,
            modified_z_score=mod_z,
            is_statistical_outlier=is_outlier,
            is_top_performer=is_top,
            replicability_score=rep_score,
            replicability_flags=rep_flags,
            bucket=bucket,
        )

    # Compute combined rank score integrating outlier lift, intent fit, velocity, and replicability
    max_vpd_by_plat: dict[str, float] = {}
    for it in items:
        max_vpd_by_plat[it.platform] = max(
            max_vpd_by_plat.get(it.platform, 1.0), it.metrics.views_per_day
        )

    for it in items:
        vpd_norm = 100.0 * (
            math.log1p(it.metrics.views_per_day)
            / max(1e-6, math.log1p(max_vpd_by_plat.get(it.platform, 1.0)))
        )
        leverage_bonus = 0.0
        if it.metrics.follower_leverage and it.metrics.follower_leverage >= 2.0:
            leverage_bonus = min(15.0, 5.0 * math.log2(it.metrics.follower_leverage))
        video_bonus = 6.0 if it.has_video else 0.0

        combined = (
            0.35 * it.metrics.viral_score
            + 0.35 * it.intent_fit_score
            + 0.15 * vpd_norm
            + 0.15 * it.metrics.replicability_score
            + leverage_bonus
            + video_bonus
        )
        it.combined_rank_score = round(min(100.0, combined), 2)

    items_sorted = sorted(items, key=lambda x: x.combined_rank_score, reverse=True)
    outliers = sorted(
        [x for x in items_sorted if x.metrics.is_statistical_outlier],
        key=lambda x: (x.metrics.viral_score * 0.5 + x.intent_fit_score * 0.5),
        reverse=True,
    )
    # Guarantee useful outlier surface even in small cohorts by including ratio >= 1.8 if empty
    if not outliers:
        outliers = sorted(
            [x for x in items_sorted if x.metrics.outlier_ratio >= 1.5],
            key=lambda x: x.metrics.outlier_ratio,
            reverse=True,
        )[:10]

    top_performers = sorted(
        [x for x in items_sorted if x.metrics.is_top_performer],
        key=lambda x: (x.intent_fit_score * 0.45 + math.log1p(x.views) * 4.0),
        reverse=True,
    )
    return items_sorted, outliers, top_performers

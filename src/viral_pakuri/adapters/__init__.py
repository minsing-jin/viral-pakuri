"""Pluggable direct-discovery adapters for YouTube, Reddit, X, and TikTok."""

from viral_pakuri.adapters.base import BaseAdapter, ChannelBaseline
from viral_pakuri.adapters.reddit import RedditAdapter
from viral_pakuri.adapters.tiktok import TikTokAdapter
from viral_pakuri.adapters.x import XAdapter
from viral_pakuri.adapters.youtube import YouTubeAdapter

__all__ = [
    "BaseAdapter",
    "ChannelBaseline",
    "YouTubeAdapter",
    "RedditAdapter",
    "XAdapter",
    "TikTokAdapter",
]

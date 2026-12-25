"""Pluggable direct-discovery adapters for YouTube, Reddit, and X."""

from viral_pakuri.adapters.base import BaseAdapter, ChannelBaseline
from viral_pakuri.adapters.reddit import RedditAdapter
from viral_pakuri.adapters.x import XAdapter
from viral_pakuri.adapters.youtube import YouTubeAdapter

__all__ = [
    "BaseAdapter",
    "ChannelBaseline",
    "YouTubeAdapter",
    "RedditAdapter",
    "XAdapter",
]

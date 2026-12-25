"""Base adapter interface for cross-platform direct discovery."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pydantic import BaseModel, Field

from viral_pakuri.models import ContentItem, PlannedQuery, Platform


class ChannelBaseline(BaseModel):
    """Historical baseline metrics for a channel, subreddit, or creator account."""

    entity_id: str
    platform: Platform
    sample_size: int = 0
    views_samples: list[int] = Field(default_factory=list)
    likes_samples: list[int] = Field(default_factory=list)
    comments_samples: list[int] = Field(default_factory=list)
    followers: int | None = None
    source: str = "cohort"


class BaseAdapter(ABC):
    platform: Platform

    @abstractmethod
    async def search(
        self,
        query: PlannedQuery,
        limit: int = 20,
        language: str = "en",
        region: str = "US",
        upload_window: str = "year",
    ) -> tuple[list[ContentItem], list[str]]:
        """Execute a direct discovery query and return (items, notes)."""

    async def fetch_baseline(self, item: ContentItem) -> ChannelBaseline | None:
        """Optionally fetch account/channel/subreddit recent posts for median outlier math."""
        return None

    async def resolve_url(self, url: str) -> ContentItem | None:
        """Resolve a user-supplied direct URL into a ContentItem."""
        return None

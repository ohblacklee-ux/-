from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import HotTopic
from app.core.time_utils import ensure_utc, utc_now
from app.schemas.market import HotTopicItem


class TopicService:
    def dedupe_topics(self, topics: list[HotTopicItem]) -> list[HotTopicItem]:
        latest_by_title: dict[str, HotTopicItem] = {}
        for item in topics:
            key = f"{item.source}:{item.title.strip().lower()}"
            existing = latest_by_title.get(key)
            if existing is None or item.created_at > existing.created_at:
                latest_by_title[key] = item
        return sorted(latest_by_title.values(), key=lambda item: (item.heat or 0), reverse=True)

    async def build_trending_topics(self, session: AsyncSession, hours: int = 8) -> list[HotTopicItem]:
        since = utc_now() - timedelta(hours=hours)
        result = await session.execute(select(HotTopic).where(HotTopic.created_at >= since))
        rows = list(result.scalars())
        aggregated: dict[str, HotTopicItem] = {}
        counts: dict[str, int] = {}

        for row in rows:
            key = row.title.strip().lower()
            counts[key] = counts.get(key, 0) + 1
            existing = aggregated.get(key)
            heat = float(row.heat) if row.heat is not None else None
            row_created_at = ensure_utc(row.created_at)
            existing_created_at = ensure_utc(existing.created_at) if existing else None
            if existing is None or (row_created_at and existing_created_at and row_created_at > existing_created_at):
                aggregated[key] = HotTopicItem(
                    source=row.source,
                    title=row.title,
                    heat=heat,
                    category=row.category,
                    summary=row.summary,
                    trend_score=(heat or 0) + counts[key] * 10,
                    mention_count=counts[key],
                    created_at=row_created_at or utc_now(),
                )

        for key, item in aggregated.items():
            item.mention_count = counts.get(key, 1)
            item.trend_score = round((item.heat or 0) + item.mention_count * 10, 2)

        return sorted(aggregated.values(), key=lambda item: item.trend_score or 0, reverse=True)[:10]

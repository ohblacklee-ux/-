from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import get_settings
from app.core.time_utils import utc_now
from app.db.models import AlertRule, HotTopic


class DemoSeedService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self.session_factory = session_factory
        self.settings = get_settings()

    async def seed_if_needed(self) -> None:
        if not self.settings.demo_mode:
            return

        async with self.session_factory() as session:
            await self._seed_alerts(session)
            await self._seed_hot_topics(session)
            await session.commit()

    async def _seed_alerts(self, session: AsyncSession) -> None:
        count = await session.scalar(select(func.count()).select_from(AlertRule))
        if count and count > 0:
            return

        rules = [
            AlertRule(
                ts_code="600519.SH",
                stock_name="贵州茅台",
                target_price=Decimal("60.50"),
                direction="gte",
                enabled=True,
                channel="log",
            ),
            AlertRule(
                ts_code="300750.SZ",
                stock_name="宁德时代",
                target_price=Decimal("23.80"),
                direction="lte",
                enabled=True,
                channel="log",
            ),
            AlertRule(
                ts_code="601127.SH",
                stock_name="赛力斯",
                target_price=Decimal("38.20"),
                direction="gte",
                enabled=True,
                channel="log",
            ),
        ]
        session.add_all(rules)

    async def _seed_hot_topics(self, session: AsyncSession) -> None:
        count = await session.scalar(select(func.count()).select_from(HotTopic))
        if count and count > 0:
            return

        now = utc_now()
        seeds = [
            ("eastmoney", "AI算力需求继续扩散", 97.0, "科技", "算力链、液冷与光模块反复活跃。", 0),
            ("cls", "低空经济盘中持续发酵", 94.0, "新质生产力", "飞行汽车与空管系统反复异动。", 20),
            ("eastmoney", "黄金资源股走强", 88.0, "周期", "资源防御方向获得资金回流。", 45),
            ("cls", "机器人概念午后回流", 90.0, "智能制造", "人形机器人和核心零部件轮动上行。", 80),
            ("eastmoney", "AI算力需求继续扩散", 96.0, "科技", "同题材二次提及，用于生成趋势榜。", 120),
            ("cls", "低空经济盘中持续发酵", 92.0, "新质生产力", "同题材重复出现，强化演示趋势统计。", 180),
        ]
        session.add_all(
            [
                HotTopic(
                    source=source,
                    title=title,
                    heat=Decimal(str(heat)),
                    category=category,
                    summary=summary,
                    created_at=now - timedelta(minutes=minutes_ago),
                )
                for source, title, heat, category, summary, minutes_ago in seeds
            ]
        )

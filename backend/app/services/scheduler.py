from __future__ import annotations

import logging
from datetime import UTC, datetime
from decimal import Decimal

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import get_settings
from app.db.models import EmotionMetric, HotTopic, MarketSnapshot
from app.schemas.market import HotTopicItem, MarketQuote
from app.services.alert_service import AlertService
from app.services.emotion_service import EmotionService
from app.services.market_data import BaseMarketDataProvider
from app.services.store import RuntimeStore
from app.services.state_tracker import StateTrackerService
from app.services.topic_service import TopicService
from app.ws.manager import ConnectionManager

logger = logging.getLogger(__name__)


class SchedulerService:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        provider: BaseMarketDataProvider,
        store: RuntimeStore,
        emotion_service: EmotionService,
        alert_service: AlertService,
        state_tracker: StateTrackerService,
        topic_service: TopicService,
        websocket_manager: ConnectionManager,
    ) -> None:
        self.settings = get_settings()
        self.session_factory = session_factory
        self.provider = provider
        self.store = store
        self.emotion_service = emotion_service
        self.alert_service = alert_service
        self.state_tracker = state_tracker
        self.topic_service = topic_service
        self.websocket_manager = websocket_manager
        self.scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")

    def start(self) -> None:
        self.scheduler.add_job(self.refresh_market, "interval", seconds=self.settings.market_fetch_interval_seconds)
        self.scheduler.add_job(self.compute_emotion, "interval", seconds=self.settings.emotion_compute_interval_seconds)
        self.scheduler.add_job(self.refresh_north_flow, "interval", seconds=self.settings.north_flow_interval_seconds)
        self.scheduler.add_job(self.refresh_hot_topics, "interval", seconds=self.settings.hot_topic_interval_seconds)
        self.scheduler.start()

    def shutdown(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)

    async def bootstrap(self) -> None:
        await self.refresh_market()
        await self.refresh_north_flow()
        await self.compute_emotion()
        await self.refresh_hot_topics()

    async def refresh_market(self) -> None:
        quotes = await self.provider.fetch_market_snapshot()
        if not quotes:
            return
        await self.store.set_quotes(quotes)
        async with self.session_factory() as session:
            await self.state_tracker.sync_market_state(session, quotes)
            session.add_all(
                [
                    MarketSnapshot(
                        ts=quote.ts,
                        ts_code=quote.ts_code,
                        name=quote.name,
                        price=Decimal(str(quote.price)),
                        pct_change=Decimal(str(quote.pct_change)),
                        volume=Decimal(str(quote.volume)) if quote.volume is not None else None,
                        turnover_rate=Decimal(str(quote.turnover_rate)) if quote.turnover_rate is not None else None,
                        main_net_inflow=Decimal(str(quote.main_net_inflow)) if quote.main_net_inflow is not None else None,
                        high_limit_price=Decimal(str(quote.high_limit_price)) if quote.high_limit_price is not None else None,
                        low_limit_price=Decimal(str(quote.low_limit_price)) if quote.low_limit_price is not None else None,
                        is_limit_up=quote.is_limit_up,
                        is_limit_down=quote.is_limit_down,
                        touched_limit_up=quote.touched_limit_up,
                    )
                    for quote in quotes
                ]
            )
            await self.alert_service.evaluate_rules(session, quotes)
            await session.commit()
        logger.info("Market snapshot updated: %s quotes", len(quotes))

    async def refresh_north_flow(self) -> None:
        value = await self.provider.fetch_north_flow()
        await self.store.set_north_flow(value)
        logger.info("North flow updated: %.2f", value)

    async def refresh_hot_topics(self) -> None:
        topics = await self.provider.fetch_hot_topics()
        topics = self.topic_service.dedupe_topics(topics)
        await self.store.set_hot_topics(topics)
        if not topics:
            return
        async with self.session_factory() as session:
            session.add_all(
                [
                    HotTopic(
                        source=item.source,
                        title=item.title,
                        heat=Decimal(str(item.heat)) if item.heat is not None else None,
                        category=item.category,
                        summary=item.summary,
                        created_at=item.created_at,
                    )
                    for item in topics
                ]
            )
            await session.commit()

    async def compute_emotion(self) -> None:
        quotes = self.store.get_quotes()
        if not quotes:
            return
        async with self.session_factory() as session:
            state_map = await self.state_tracker.sync_market_state(session, quotes)
            payload = self.emotion_service.compute_metric(quotes, self.store.latest_north_flow, state_map)
            await self.store.set_emotion(payload)
            session.add(
                EmotionMetric(
                    ts=payload.ts,
                    up_count=payload.up_count,
                    down_count=payload.down_count,
                    flat_count=payload.flat_count,
                    limit_up=payload.limit_up,
                    limit_down=payload.limit_down,
                    max_board_height=payload.max_board_height,
                    touched_limit_up=payload.touched_limit_up,
                    broken_limit_up=payload.broken_limit_up,
                    bomb_rate=Decimal(str(payload.bomb_rate)),
                    north_net_inflow=Decimal(str(payload.north_net_inflow)),
                    emotion_score=Decimal(str(payload.emotion_score)),
                )
            )
            await session.commit()

        await self.websocket_manager.broadcast_json(
            "emotion",
            {"type": "update", "data": payload.model_dump(mode="json")},
        )
        await self.websocket_manager.broadcast_json(
            "market",
            {
                "type": "market_update",
                "data": {
                    "updated_at": datetime.now(UTC).isoformat(),
                    "quotes": [item.model_dump(mode="json") for item in quotes[:30]],
                },
            },
        )

from __future__ import annotations

import json
from collections import deque
from datetime import UTC, datetime

from app.schemas.emotion import EmotionMetricPayload
from app.schemas.market import HotTopicItem, MarketQuote


class InMemoryRedis:
    def __init__(self) -> None:
        self.kv: dict[str, object] = {}
        self.streams: dict[str, list[dict[str, object]]] = {}

    async def set(self, key: str, value: object) -> bool:
        self.kv[key] = value
        return True

    async def xadd(self, stream: str, payload: dict[str, object]) -> str:
        self.streams.setdefault(stream, []).append(payload)
        return f"{len(self.streams[stream])}-0"


class RuntimeStore:
    def __init__(self, redis_client: InMemoryRedis | object) -> None:
        self.redis = redis_client
        self.latest_quotes: list[MarketQuote] = []
        self.latest_emotion: EmotionMetricPayload | None = None
        self.latest_north_flow: float = 0.0
        self.latest_hot_topics: deque[HotTopicItem] = deque(maxlen=20)

    async def set_quotes(self, quotes: list[MarketQuote]) -> None:
        self.latest_quotes = quotes
        payload = [quote.model_dump(mode="json") for quote in quotes]
        await self.redis.set("market:latest", json.dumps(payload, ensure_ascii=False))
        await self.redis.xadd("stream:market", {"payload": json.dumps(payload[:50], ensure_ascii=False)})

    async def set_emotion(self, payload: EmotionMetricPayload) -> None:
        self.latest_emotion = payload
        data = payload.model_dump(mode="json")
        await self.redis.set("emotion:latest", json.dumps(data, ensure_ascii=False))
        await self.redis.xadd("stream:emotion", {"payload": json.dumps(data, ensure_ascii=False)})

    async def set_north_flow(self, value: float) -> None:
        self.latest_north_flow = value
        await self.redis.set("north:latest", value)

    async def set_hot_topics(self, items: list[HotTopicItem]) -> None:
        self.latest_hot_topics = deque(items, maxlen=20)
        payload = [item.model_dump(mode="json") for item in items]
        await self.redis.set("topics:latest", json.dumps(payload, ensure_ascii=False))

    def get_quotes(self) -> list[MarketQuote]:
        return self.latest_quotes

    def get_emotion(self) -> EmotionMetricPayload | None:
        return self.latest_emotion

    def get_hot_topics(self) -> list[HotTopicItem]:
        return list(self.latest_hot_topics)

    @staticmethod
    def now() -> datetime:
        return datetime.now(UTC)

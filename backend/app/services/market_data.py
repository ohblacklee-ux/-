from __future__ import annotations

import asyncio
import logging
import random
from collections.abc import Sequence
from datetime import UTC, date, datetime

import httpx

from app.core.config import Settings, get_settings
from app.schemas.market import HotTopicItem, MarketQuote

logger = logging.getLogger(__name__)


def _safe_float(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, str) and value.strip() in {"", "-", "--"}:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _first(record: dict[str, object], *keys: str) -> object:
    for key in keys:
        if key in record:
            return record[key]
    return None


def _limit_pct_by_code(code: str) -> float:
    if code.startswith(("300", "688")):
        return 0.2
    if code.startswith(("830", "831", "832", "833", "834", "835", "836", "837", "838", "839", "870", "871", "872", "873", "874", "875", "876", "877", "878", "879")):
        return 0.3
    return 0.1


class BaseMarketDataProvider:
    async def fetch_market_snapshot(self) -> list[MarketQuote]:
        raise NotImplementedError

    async def fetch_north_flow(self) -> float:
        return 0.0

    async def fetch_hot_topics(self) -> list[HotTopicItem]:
        return []


class MockMarketDataProvider(BaseMarketDataProvider):
    async def fetch_market_snapshot(self) -> list[MarketQuote]:
        now = datetime.now(UTC)
        symbols = [
            ("000001.SZ", "平安银行"),
            ("300750.SZ", "宁德时代"),
            ("600519.SH", "贵州茅台"),
            ("002594.SZ", "比亚迪"),
            ("601127.SH", "赛力斯"),
            ("688256.SH", "寒武纪"),
            ("601138.SH", "工业富联"),
            ("002475.SZ", "立讯精密"),
            ("600036.SH", "招商银行"),
            ("000333.SZ", "美的集团"),
        ]
        quotes: list[MarketQuote] = []
        for idx, (ts_code, name) in enumerate(symbols, start=1):
            pct_change = round(random.uniform(-6.5, 8.8), 2)
            price = round(10 + idx * 7.1 + pct_change / 10, 2)
            turnover = round(random.uniform(0.5, 16), 2)
            inflow = round(random.uniform(-3.5e8, 4.8e8), 2)
            high_limit = round(price * 1.1, 2)
            low_limit = round(price * 0.9, 2)
            quotes.append(
                MarketQuote(
                    ts_code=ts_code,
                    name=name,
                    price=price,
                    pct_change=pct_change,
                    volume=round(random.uniform(5e6, 8e8), 2),
                    turnover_rate=turnover,
                    main_net_inflow=inflow,
                    high_limit_price=high_limit,
                    low_limit_price=low_limit,
                    is_limit_up=pct_change >= 9.8,
                    is_limit_down=pct_change <= -9.8,
                    touched_limit_up=pct_change >= 9.5,
                    listed_days=2000,
                    ts=now,
                )
            )
        return quotes

    async def fetch_north_flow(self) -> float:
        return round(random.uniform(-28e8, 35e8), 2)

    async def fetch_hot_topics(self) -> list[HotTopicItem]:
        now = datetime.now(UTC)
        topics = [
            ("eastmoney", "AI算力板块热度升温", 96.0, "科技"),
            ("cls", "低空经济概念活跃", 91.0, "新质生产力"),
            ("eastmoney", "黄金资源股走强", 89.0, "周期"),
            ("cls", "机器人产业链再度冲高", 93.0, "智能制造"),
            ("eastmoney", "固态电池题材持续轮动", 87.0, "新能源"),
            ("cls", "半导体设备订单预期改善", 84.0, "半导体"),
        ]
        return [
            HotTopicItem(
                source=source,
                title=title,
                heat=heat,
                category=category,
                summary="来自公开资讯热度抓取的示例数据",
                trend_score=heat + 8,
                mention_count=1,
                created_at=now,
            )
            for source, title, heat, category in topics
        ]


class AkshareMarketDataProvider(BaseMarketDataProvider):
    def __init__(self, settings: Settings) -> None:
        import akshare as ak  # noqa: PLC0415

        self.ak = ak
        self.settings = settings
        self.client = httpx.AsyncClient(
            timeout=10.0,
            headers={
                "User-Agent": random.choice(
                    [
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
                        "Mozilla/5.0 (X11; Linux x86_64)",
                    ]
                )
            },
        )

    async def fetch_market_snapshot(self) -> list[MarketQuote]:
        frame = await asyncio.to_thread(self.ak.stock_zh_a_spot_em)
        records = frame.to_dict("records")
        now = datetime.now(UTC)
        items: list[MarketQuote] = []
        today = date.today()
        for row in records:
            name = str(_first(row, "名称", "name") or "").strip()
            if not name or name.startswith("ST") or "ST" in name:
                continue

            list_date_raw = _first(row, "上市时间", "上市日期")
            listed_days = None
            if list_date_raw:
                try:
                    listed_date = datetime.strptime(str(int(list_date_raw)), "%Y%m%d").date()
                    listed_days = (today - listed_date).days
                except ValueError:
                    listed_days = None
            if listed_days is not None and listed_days < self.settings.exclude_new_stock_days:
                continue

            code = str(_first(row, "代码", "代码代码", "symbol", "ts_code") or "").strip()
            if not code:
                continue

            exchange = ".SH" if code.startswith("6") else ".SZ"
            pct_change = _safe_float(_first(row, "涨跌幅", "pct_change")) or 0.0
            price = _safe_float(_first(row, "最新价", "price")) or 0.0
            high_limit = _safe_float(_first(row, "涨停价", "high_limit_price"))
            low_limit = _safe_float(_first(row, "跌停价", "low_limit_price"))
            limit_pct = _limit_pct_by_code(code)
            upper_touch_threshold = limit_pct * 100 - 0.3
            lower_touch_threshold = -(limit_pct * 100 - 0.3)
            items.append(
                MarketQuote(
                    ts_code=f"{code}{exchange}",
                    name=name,
                    price=price,
                    pct_change=pct_change,
                    volume=_safe_float(_first(row, "成交量", "volume")),
                    turnover_rate=_safe_float(_first(row, "换手率", "turnover_rate")),
                    main_net_inflow=_safe_float(_first(row, "主力净流入", "main_net_inflow")),
                    high_limit_price=high_limit,
                    low_limit_price=low_limit,
                    is_limit_up=bool((high_limit and price >= high_limit) or pct_change >= limit_pct * 100 - 0.05),
                    is_limit_down=bool((low_limit and price <= low_limit) or pct_change <= -(limit_pct * 100 - 0.05)),
                    touched_limit_up=bool((high_limit and price >= high_limit * 0.995) or pct_change >= upper_touch_threshold),
                    listed_days=listed_days,
                    ts=now,
                )
            )
        return items

    async def fetch_north_flow(self) -> float:
        frame = await asyncio.to_thread(self.ak.stock_hsgt_north_net_flow_in_em)
        if frame.empty:
            return 0.0
        latest = frame.iloc[-1].to_dict()
        value = _first(latest, "value", "净流入", "当日资金流入", "北向资金")
        return _safe_float(value) or 0.0

    async def fetch_hot_topics(self) -> list[HotTopicItem]:
        await asyncio.sleep(random.uniform(0.3, 1.2))
        topics: list[HotTopicItem] = []

        eastmoney_url = "https://np-listapi.eastmoney.com/comm/web/getHotRankData"
        cls_url = "https://www.cls.cn/nodeapi/themes/telegraphList"

        for source, url in (("eastmoney", eastmoney_url), ("cls", cls_url)):
            try:
                response = await self.client.get(url)
                response.raise_for_status()
                payload = response.json()
            except Exception as exc:  # noqa: BLE001
                logger.warning("Hot topic fetch failed for %s: %s", source, exc)
                continue

            topics.extend(self._normalize_hot_topics(source, payload))
            if len(topics) >= 10:
                break
        return topics[:10]

    def _normalize_hot_topics(self, source: str, payload: dict[str, object]) -> list[HotTopicItem]:
        now = datetime.now(UTC)
        output: list[HotTopicItem] = []
        candidates: Sequence[dict[str, object]] = []
        if source == "eastmoney":
            data = payload.get("data")
            if isinstance(data, list):
                candidates = [item for item in data if isinstance(item, dict)]
        elif source == "cls":
            data = payload.get("data") or {}
            if isinstance(data, dict):
                roll_data = data.get("roll_data") or []
                if isinstance(roll_data, list):
                    candidates = [item for item in roll_data if isinstance(item, dict)]

        for item in candidates[:10]:
            title = str(_first(item, "title", "name", "topic_name") or "").strip()
            if not title:
                continue
            output.append(
                HotTopicItem(
                    source=source,
                    title=title,
                    heat=_safe_float(_first(item, "heat", "score", "hot")),
                    category=str(_first(item, "tag", "category") or "") or None,
                    summary=str(_first(item, "digest", "summary") or "") or None,
                    created_at=now,
                )
            )
        return output


def build_provider() -> BaseMarketDataProvider:
    settings = get_settings()
    if settings.use_mock_data:
        logger.info("Using mock market data provider")
        return MockMarketDataProvider()
    try:
        provider = AkshareMarketDataProvider(settings)
        logger.info("Using AkShare market data provider")
        return provider
    except Exception as exc:  # noqa: BLE001
        logger.warning("Falling back to mock provider: %s", exc)
        return MockMarketDataProvider()

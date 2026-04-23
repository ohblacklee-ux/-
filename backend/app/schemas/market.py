from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class MarketQuote(BaseModel):
    ts_code: str
    name: str
    price: float
    pct_change: float
    volume: float | None = None
    turnover_rate: float | None = None
    main_net_inflow: float | None = None
    high_limit_price: float | None = None
    low_limit_price: float | None = None
    is_limit_up: bool = False
    is_limit_down: bool = False
    touched_limit_up: bool = False
    board_height: int = 0
    listed_days: int | None = None
    ts: datetime


class MarketOverview(BaseModel):
    updated_at: datetime
    total_stocks: int
    up_count: int
    down_count: int
    flat_count: int
    limit_up: int
    limit_down: int
    north_net_inflow: float = 0


class RankingItem(BaseModel):
    ts_code: str
    name: str
    value: float | None = None
    pct_change: float
    price: float


class TopMoversResponse(BaseModel):
    updated_at: datetime
    turnover_top10: list[RankingItem] = Field(default_factory=list)
    inflow_top10: list[RankingItem] = Field(default_factory=list)
    shrink_volume_risers: list[RankingItem] = Field(default_factory=list)
    breakout_volume_risers: list[RankingItem] = Field(default_factory=list)


class HotTopicItem(BaseModel):
    source: str
    title: str
    heat: float | None = None
    category: str | None = None
    summary: str | None = None
    trend_score: float | None = None
    mention_count: int | None = None
    created_at: datetime


class BoardLeaderItem(BaseModel):
    ts_code: str
    name: str
    board_height: int
    pct_change: float
    is_limit_up: bool
    touched_limit_up: bool


class BoardLeaderResponse(BaseModel):
    updated_at: datetime
    items: list[BoardLeaderItem] = Field(default_factory=list)

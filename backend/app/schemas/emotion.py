from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class EmotionMetricPayload(BaseModel):
    ts: datetime
    up_count: int
    down_count: int
    flat_count: int
    limit_up: int
    limit_down: int
    max_board_height: int
    touched_limit_up: int
    broken_limit_up: int
    bomb_rate: float
    north_net_inflow: float
    emotion_score: float


class EmotionStreamEvent(BaseModel):
    type: str = "update"
    data: EmotionMetricPayload


class AlertRuleCreate(BaseModel):
    ts_code: str
    stock_name: str | None = None
    target_price: float
    direction: str = Field(default="gte", pattern="^(gte|lte)$")
    enabled: bool = True
    channel: str = "log"


class AlertRuleRead(AlertRuleCreate):
    id: int
    last_triggered_at: datetime | None = None

    class Config:
        from_attributes = True

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class StockBasic(Base):
    __tablename__ = "stock_basic"

    ts_code: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    list_date: Mapped[date | None] = mapped_column(Date, nullable=True)


class MarketSnapshot(Base):
    __tablename__ = "market_snapshot"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    ts_code: Mapped[str] = mapped_column(String(16), index=True)
    name: Mapped[str] = mapped_column(String(64))
    price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    pct_change: Mapped[Decimal] = mapped_column(Numeric(10, 4))
    volume: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    turnover_rate: Mapped[Decimal | None] = mapped_column(Numeric(10, 4), nullable=True)
    main_net_inflow: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    high_limit_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    low_limit_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    is_limit_up: Mapped[bool] = mapped_column(Boolean, default=False)
    is_limit_down: Mapped[bool] = mapped_column(Boolean, default=False)
    touched_limit_up: Mapped[bool] = mapped_column(Boolean, default=False)


class EmotionMetric(Base):
    __tablename__ = "emotion_metrics"

    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    up_count: Mapped[int]
    down_count: Mapped[int]
    flat_count: Mapped[int]
    limit_up: Mapped[int]
    limit_down: Mapped[int]
    max_board_height: Mapped[int]
    touched_limit_up: Mapped[int]
    broken_limit_up: Mapped[int]
    bomb_rate: Mapped[Decimal] = mapped_column(Numeric(10, 4))
    north_net_inflow: Mapped[Decimal] = mapped_column(Numeric(18, 2))
    emotion_score: Mapped[Decimal] = mapped_column(Numeric(10, 4))


class StockEmotionState(Base):
    __tablename__ = "stock_emotion_state"

    ts_code: Mapped[str] = mapped_column(String(16), primary_key=True)
    stock_name: Mapped[str] = mapped_column(String(64))
    board_height: Mapped[int] = mapped_column(default=0)
    touched_limit_up: Mapped[bool] = mapped_column(Boolean, default=False)
    is_limit_up: Mapped[bool] = mapped_column(Boolean, default=False)
    intraday_touch_count: Mapped[int] = mapped_column(default=0)
    last_limit_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class AlertRule(Base):
    __tablename__ = "alert_rules"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ts_code: Mapped[str] = mapped_column(String(16), index=True)
    stock_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_price: Mapped[Decimal] = mapped_column(Numeric(18, 4))
    direction: Mapped[str] = mapped_column(String(8), default="gte")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    channel: Mapped[str] = mapped_column(String(32), default="log")
    last_triggered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class HotTopic(Base):
    __tablename__ = "hot_topics"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(32), index=True)
    title: Mapped[str] = mapped_column(String(255))
    heat: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.time_utils import ensure_utc, utc_now
from app.db.models import AlertRule
from app.schemas.emotion import AlertRuleCreate
from app.schemas.market import MarketQuote
from app.services.notify import NotificationService


class AlertService:
    def __init__(self, notifier: NotificationService) -> None:
        self.notifier = notifier
        self.settings = get_settings()

    async def list_rules(self, session: AsyncSession) -> list[AlertRule]:
        result = await session.execute(select(AlertRule).order_by(AlertRule.id.desc()))
        return list(result.scalars())

    async def create_rule(self, session: AsyncSession, payload: AlertRuleCreate) -> AlertRule:
        rule = AlertRule(
            ts_code=payload.ts_code,
            stock_name=payload.stock_name,
            target_price=Decimal(str(payload.target_price)),
            direction=payload.direction,
            enabled=payload.enabled,
            channel=payload.channel,
        )
        session.add(rule)
        await session.commit()
        await session.refresh(rule)
        return rule

    async def evaluate_rules(self, session: AsyncSession, quotes: list[MarketQuote]) -> None:
        if not quotes:
            return
        quote_map = {item.ts_code: item for item in quotes}
        result = await session.execute(select(AlertRule).where(AlertRule.enabled.is_(True)))
        rules = list(result.scalars())
        now = utc_now()
        cooldown = timedelta(seconds=self.settings.alert_cooldown_seconds)

        for rule in rules:
            quote = quote_map.get(rule.ts_code)
            if not quote:
                continue
            last_triggered_at = ensure_utc(rule.last_triggered_at)
            if last_triggered_at and now - last_triggered_at < cooldown:
                continue

            hit = quote.price >= float(rule.target_price) if rule.direction == "gte" else quote.price <= float(rule.target_price)
            if not hit:
                continue

            rule.last_triggered_at = now
            title = f"价格预警 {quote.name}({quote.ts_code})"
            content = f"最新价 {quote.price:.2f}，已触达目标价 {float(rule.target_price):.2f}"
            await self.notifier.send(title=title, content=content, channel=rule.channel)

        await session.commit()

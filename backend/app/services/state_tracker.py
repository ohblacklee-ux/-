from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import StockEmotionState
from app.schemas.market import MarketQuote


class StateTrackerService:
    async def sync_market_state(self, session: AsyncSession, quotes: list[MarketQuote]) -> dict[str, StockEmotionState]:
        if not quotes:
            return {}

        codes = [item.ts_code for item in quotes]
        result = await session.execute(select(StockEmotionState).where(StockEmotionState.ts_code.in_(codes)))
        existing = {item.ts_code: item for item in result.scalars()}
        today = self._trading_date(quotes[0].ts)

        for quote in quotes:
            state = existing.get(quote.ts_code)
            if state is None:
                state = StockEmotionState(
                    ts_code=quote.ts_code,
                    stock_name=quote.name,
                    board_height=0,
                    touched_limit_up=False,
                    is_limit_up=False,
                    intraday_touch_count=0,
                    last_limit_up_date=None,
                    updated_at=quote.ts,
                )
                session.add(state)
                existing[quote.ts_code] = state

            state.stock_name = quote.name
            state.updated_at = quote.ts

            if state.last_limit_up_date != today:
                state.touched_limit_up = False
                state.intraday_touch_count = 0

            if quote.touched_limit_up and not state.touched_limit_up:
                state.touched_limit_up = True
                state.intraday_touch_count += 1
            elif quote.touched_limit_up:
                state.intraday_touch_count += 1

            previous_limit_up_day = state.last_limit_up_date
            if quote.is_limit_up:
                if previous_limit_up_day == today:
                    pass
                elif previous_limit_up_day and 1 <= (today - previous_limit_up_day).days <= 4:
                    state.board_height += 1
                else:
                    state.board_height = 1
                state.last_limit_up_date = today
            elif previous_limit_up_day != today:
                state.board_height = 0

            state.is_limit_up = quote.is_limit_up
            quote.board_height = state.board_height
            quote.touched_limit_up = state.touched_limit_up or quote.touched_limit_up

        await session.flush()
        return existing

    @staticmethod
    def _trading_date(ts: datetime) -> date:
        return ts.astimezone(UTC).date()

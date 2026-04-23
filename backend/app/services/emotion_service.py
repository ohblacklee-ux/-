from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from app.db.models import StockEmotionState
from app.schemas.emotion import EmotionMetricPayload
from app.schemas.market import BoardLeaderItem, BoardLeaderResponse, MarketOverview, MarketQuote, RankingItem, TopMoversResponse


def _normalize(value: float, lower: float, upper: float, reverse: bool = False) -> float:
    if upper <= lower:
        return 0.0
    value = max(lower, min(value, upper))
    result = (value - lower) / (upper - lower)
    return 1 - result if reverse else result


@dataclass
class EmotionService:
    def build_overview(self, quotes: list[MarketQuote], north_net_inflow: float) -> MarketOverview:
        up_count = sum(1 for item in quotes if item.pct_change > 0)
        down_count = sum(1 for item in quotes if item.pct_change < 0)
        flat_count = max(len(quotes) - up_count - down_count, 0)
        limit_up = sum(1 for item in quotes if item.is_limit_up)
        limit_down = sum(1 for item in quotes if item.is_limit_down)
        updated_at = quotes[0].ts if quotes else datetime.now(UTC)
        return MarketOverview(
            updated_at=updated_at,
            total_stocks=len(quotes),
            up_count=up_count,
            down_count=down_count,
            flat_count=flat_count,
            limit_up=limit_up,
            limit_down=limit_down,
            north_net_inflow=north_net_inflow,
        )

    def compute_metric(
        self,
        quotes: list[MarketQuote],
        north_net_inflow: float,
        state_map: dict[str, StockEmotionState] | None = None,
    ) -> EmotionMetricPayload:
        overview = self.build_overview(quotes, north_net_inflow)
        ratio = overview.up_count / max(overview.down_count, 1)
        state_map = state_map or {}
        touched_limit_up = sum(1 for item in quotes if state_map.get(item.ts_code, None) and state_map[item.ts_code].touched_limit_up)
        if touched_limit_up == 0:
            touched_limit_up = sum(1 for item in quotes if item.touched_limit_up)
        broken_limit_up = sum(
            1
            for item in quotes
            if (state_map.get(item.ts_code).touched_limit_up if state_map.get(item.ts_code) else item.touched_limit_up)
            and not item.is_limit_up
        )
        bomb_rate = broken_limit_up / max(touched_limit_up, 1)
        bomb_rate = max(0.0, min(bomb_rate, 1.0))
        max_board_height = max((state_map.get(item.ts_code).board_height if state_map.get(item.ts_code) else item.board_height for item in quotes), default=0)

        score = (
            _normalize(ratio, 0.4, 2.2) * 0.2
            + _normalize(max_board_height, 1, 7) * 0.15
            + _normalize(bomb_rate, 0.0, 0.45, reverse=True) * 0.15
            + _normalize(north_net_inflow, -5e9, 5e9) * 0.2
            + _normalize(overview.limit_up - overview.limit_down, -80, 120) * 0.1
            + _normalize(sum(item.pct_change for item in quotes) / max(len(quotes), 1), -2.5, 3.5) * 0.2
        ) * 100

        return EmotionMetricPayload(
            ts=overview.updated_at,
            up_count=overview.up_count,
            down_count=overview.down_count,
            flat_count=overview.flat_count,
            limit_up=overview.limit_up,
            limit_down=overview.limit_down,
            max_board_height=max_board_height,
            touched_limit_up=touched_limit_up,
            broken_limit_up=broken_limit_up,
            bomb_rate=round(bomb_rate, 4),
            north_net_inflow=round(north_net_inflow, 2),
            emotion_score=round(score, 2),
        )

    def top_movers(self, quotes: list[MarketQuote]) -> TopMoversResponse:
        sorted_quotes = sorted(quotes, key=lambda item: item.pct_change, reverse=True)
        updated_at = quotes[0].ts if quotes else datetime.now(UTC)

        def ranking(items: list[MarketQuote], field: str | None = None) -> list[RankingItem]:
            output: list[RankingItem] = []
            for item in items[:10]:
                output.append(
                    RankingItem(
                        ts_code=item.ts_code,
                        name=item.name,
                        value=getattr(item, field) if field else None,
                        pct_change=item.pct_change,
                        price=item.price,
                    )
                )
            return output

        turnover = sorted(quotes, key=lambda item: item.turnover_rate or 0, reverse=True)
        inflow = sorted(quotes, key=lambda item: item.main_net_inflow or 0, reverse=True)
        breakout = sorted(
            [item for item in quotes if item.pct_change > 0 and (item.volume or 0) >= 5e7],
            key=lambda item: (item.volume or 0),
            reverse=True,
        )
        shrink = sorted(
            [item for item in sorted_quotes if item.pct_change > 0 and (item.volume or 0) < 8e7],
            key=lambda item: item.pct_change,
            reverse=True,
        )
        return TopMoversResponse(
            updated_at=updated_at,
            turnover_top10=ranking(turnover, "turnover_rate"),
            inflow_top10=ranking(inflow, "main_net_inflow"),
            shrink_volume_risers=ranking(shrink),
            breakout_volume_risers=ranking(breakout, "volume"),
        )

    def board_leaders(self, quotes: list[MarketQuote]) -> BoardLeaderResponse:
        updated_at = quotes[0].ts if quotes else datetime.now(UTC)
        ranked = sorted(
            quotes,
            key=lambda item: (item.board_height, item.is_limit_up, item.pct_change, item.volume or 0),
            reverse=True,
        )
        return BoardLeaderResponse(
            updated_at=updated_at,
            items=[
                BoardLeaderItem(
                    ts_code=item.ts_code,
                    name=item.name,
                    board_height=item.board_height,
                    pct_change=item.pct_change,
                    is_limit_up=item.is_limit_up,
                    touched_limit_up=item.touched_limit_up,
                )
                for item in ranked[:10]
                if item.board_height > 0 or item.touched_limit_up
            ],
        )

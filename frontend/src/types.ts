export interface EmotionMetricPayload {
  ts: string;
  up_count: number;
  down_count: number;
  flat_count: number;
  limit_up: number;
  limit_down: number;
  max_board_height: number;
  touched_limit_up: number;
  broken_limit_up: number;
  bomb_rate: number;
  north_net_inflow: number;
  emotion_score: number;
}

export interface MarketOverview {
  updated_at: string;
  total_stocks: number;
  up_count: number;
  down_count: number;
  flat_count: number;
  limit_up: number;
  limit_down: number;
  north_net_inflow: number;
}

export interface MarketQuote {
  ts_code: string;
  name: string;
  price: number;
  pct_change: number;
  volume?: number | null;
  turnover_rate?: number | null;
  main_net_inflow?: number | null;
  high_limit_price?: number | null;
  low_limit_price?: number | null;
  is_limit_up: boolean;
  is_limit_down: boolean;
  touched_limit_up: boolean;
  board_height: number;
  listed_days?: number | null;
  ts: string;
}

export interface RankingItem {
  ts_code: string;
  name: string;
  value?: number | null;
  pct_change: number;
  price: number;
}

export interface TopMoversResponse {
  updated_at: string;
  turnover_top10: RankingItem[];
  inflow_top10: RankingItem[];
  shrink_volume_risers: RankingItem[];
  breakout_volume_risers: RankingItem[];
}

export interface HotTopicItem {
  source: string;
  title: string;
  heat?: number | null;
  category?: string | null;
  summary?: string | null;
  trend_score?: number | null;
  mention_count?: number | null;
  created_at: string;
}

export interface BoardLeaderItem {
  ts_code: string;
  name: string;
  board_height: number;
  pct_change: number;
  is_limit_up: boolean;
  touched_limit_up: boolean;
}

export interface BoardLeaderResponse {
  updated_at: string;
  items: BoardLeaderItem[];
}

export interface AlertRule {
  id: number;
  ts_code: string;
  stock_name?: string | null;
  target_price: number;
  direction: "gte" | "lte";
  enabled: boolean;
  channel: string;
  last_triggered_at?: string | null;
}

import type {
  AlertRule,
  BoardLeaderResponse,
  EmotionMetricPayload,
  HotTopicItem,
  MarketOverview,
  MarketQuote,
  TopMoversResponse
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000/api";
const WS_BASE = (import.meta.env.VITE_WS_BASE ?? "ws://localhost:8000/api").replace(/^http/, "ws");

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options
  });
  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  getEmotion: () => request<EmotionMetricPayload | null>("/emotion/latest"),
  getOverview: () => request<MarketOverview>("/market/overview"),
  getTopMovers: () => request<TopMoversResponse>("/market/top-movers"),
  getLiveQuotes: () => request<MarketQuote[]>("/market/live"),
  getBoardLeaders: () => request<BoardLeaderResponse>("/market/board-leaders"),
  getHotTopics: () => request<HotTopicItem[]>("/topics/hot"),
  getTrendingTopics: () => request<HotTopicItem[]>("/topics/trending"),
  getAlerts: () => request<AlertRule[]>("/alerts"),
  createAlert: (payload: {
    ts_code: string;
    stock_name?: string;
    target_price: number;
    direction: "gte" | "lte";
    channel: string;
  }) =>
    request<AlertRule>("/alerts", {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  openEmotionSocket: () => new WebSocket(`${WS_BASE}/ws/emotion`)
};

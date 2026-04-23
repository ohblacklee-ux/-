<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from "vue";

import { api } from "./api";
import type {
  AlertRule,
  BoardLeaderResponse,
  EmotionMetricPayload,
  HotTopicItem,
  MarketOverview,
  MarketQuote,
  RankingItem,
  TopMoversResponse
} from "./types";

const loading = ref(true);
const wsState = ref("connecting");
const emotion = ref<EmotionMetricPayload | null>(null);
const overview = ref<MarketOverview | null>(null);
const liveQuotes = ref<MarketQuote[]>([]);
const hotTopics = ref<HotTopicItem[]>([]);
const trendingTopics = ref<HotTopicItem[]>([]);
const alerts = ref<AlertRule[]>([]);
const boardLeaders = ref<BoardLeaderResponse>({ updated_at: "", items: [] });
const topMovers = ref<TopMoversResponse>({
  updated_at: "",
  turnover_top10: [],
  inflow_top10: [],
  shrink_volume_risers: [],
  breakout_volume_risers: []
});

const alertForm = reactive({
  ts_code: "",
  stock_name: "",
  target_price: "",
  direction: "gte" as "gte" | "lte",
  channel: "log"
});

let emotionSocket: WebSocket | null = null;
let refreshTimer: number | null = null;

const emotionLabel = computed(() => {
  const score = emotion.value?.emotion_score ?? 0;
  if (score >= 75) return "高亢";
  if (score >= 55) return "偏强";
  if (score >= 35) return "震荡";
  return "偏弱";
});

const marketBreadth = computed(() => {
  const data = overview.value;
  if (!data) return 0;
  return Math.round((data.up_count / Math.max(data.total_stocks, 1)) * 100);
});

const liveLeaders = computed(() => [...liveQuotes.value].sort((a, b) => b.pct_change - a.pct_change).slice(0, 10));

function formatNumber(value?: number | null): string {
  if (value === undefined || value === null) return "--";
  if (Math.abs(value) >= 1e8) return `${(value / 1e8).toFixed(2)}亿`;
  if (Math.abs(value) >= 1e4) return `${(value / 1e4).toFixed(2)}万`;
  return value.toFixed(2);
}

function scoreRingStyle(score: number): string {
  return `conic-gradient(var(--accent) ${score * 3.6}deg, rgba(255,255,255,0.08) 0deg)`;
}

async function loadDashboard(): Promise<void> {
  const [emotionResp, overviewResp, liveResp, moversResp, boardResp, topicsResp, trendingResp, alertsResp] = await Promise.all([
    api.getEmotion(),
    api.getOverview(),
    api.getLiveQuotes(),
    api.getTopMovers(),
    api.getBoardLeaders(),
    api.getHotTopics(),
    api.getTrendingTopics(),
    api.getAlerts()
  ]);
  emotion.value = emotionResp;
  overview.value = overviewResp;
  liveQuotes.value = liveResp;
  topMovers.value = moversResp;
  boardLeaders.value = boardResp;
  hotTopics.value = topicsResp;
  trendingTopics.value = trendingResp;
  alerts.value = alertsResp;
  loading.value = false;
}

async function submitAlert(): Promise<void> {
  if (!alertForm.ts_code || !alertForm.target_price) return;
  const created = await api.createAlert({
    ts_code: alertForm.ts_code.toUpperCase(),
    stock_name: alertForm.stock_name || undefined,
    target_price: Number(alertForm.target_price),
    direction: alertForm.direction,
    channel: alertForm.channel
  });
  alerts.value = [created, ...alerts.value];
  alertForm.ts_code = "";
  alertForm.stock_name = "";
  alertForm.target_price = "";
}

function connectEmotionSocket(): void {
  emotionSocket = api.openEmotionSocket();
  emotionSocket.onopen = () => {
    wsState.value = "online";
  };
  emotionSocket.onmessage = (event) => {
    const payload = JSON.parse(event.data) as { type: string; data: EmotionMetricPayload };
    if (payload.data) {
      emotion.value = payload.data;
    }
  };
  emotionSocket.onclose = () => {
    wsState.value = "reconnecting";
    window.setTimeout(connectEmotionSocket, 2000);
  };
  emotionSocket.onerror = () => {
    wsState.value = "error";
  };
}

onMounted(async () => {
  await loadDashboard();
  connectEmotionSocket();
  refreshTimer = window.setInterval(loadDashboard, 15000);
});

onBeforeUnmount(() => {
  emotionSocket?.close();
  if (refreshTimer) {
    window.clearInterval(refreshTimer);
  }
});

function leaderboardTitle(items: RankingItem[]): string {
  return items.length ? `${items.length} 只股票` : "暂无数据";
}
</script>

<template>
  <div class="page-shell">
    <header class="hero">
      <div>
        <p class="eyebrow">Tonghuashun-Style Red Radar</p>
        <h1>A股情绪雷达系统</h1>
        <p class="hero-copy">
          准实时监控全市场情绪、涨跌结构、热点题材与价格预警，首版按开源自部署方案落地。
        </p>
      </div>
      <div class="hero-meta">
        <div class="status-pill">数据源: {{ wsState }}</div>
        <div class="status-pill">更新时间: {{ overview?.updated_at?.slice(11, 19) || "--" }}</div>
      </div>
    </header>

    <main class="dashboard" v-if="!loading">
      <section class="panel flow-panel">
        <div class="panel-title">
          <h2>实时行情流</h2>
          <span>{{ liveQuotes.length }} 只样本</span>
        </div>
        <div class="ticker-list">
          <article v-for="quote in liveLeaders" :key="quote.ts_code" class="ticker-card">
            <div>
              <strong>{{ quote.name }}</strong>
              <p>{{ quote.ts_code }}</p>
            </div>
            <div class="align-right">
              <strong :class="quote.pct_change >= 0 ? 'rise' : 'fall'">
                {{ quote.pct_change > 0 ? "+" : "" }}{{ quote.pct_change.toFixed(2) }}%
              </strong>
              <p>{{ quote.price.toFixed(2) }}</p>
            </div>
          </article>
        </div>
      </section>

      <section class="panel center-panel">
        <div class="panel-title">
          <h2>情绪仪表盘</h2>
          <span>{{ emotionLabel }}</span>
        </div>
        <div class="score-area">
          <div class="score-ring" :style="{ background: scoreRingStyle(emotion?.emotion_score ?? 0) }">
            <div class="score-ring-inner">
              <strong>{{ (emotion?.emotion_score ?? 0).toFixed(1) }}</strong>
              <span>Emotion</span>
            </div>
          </div>
          <div class="metric-grid">
            <div class="metric-card">
              <span>上涨家数</span>
              <strong>{{ overview?.up_count ?? 0 }}</strong>
            </div>
            <div class="metric-card">
              <span>下跌家数</span>
              <strong>{{ overview?.down_count ?? 0 }}</strong>
            </div>
            <div class="metric-card">
              <span>炸板率</span>
              <strong>{{ ((emotion?.bomb_rate ?? 0) * 100).toFixed(1) }}%</strong>
            </div>
            <div class="metric-card">
              <span>连板高度</span>
              <strong>{{ emotion?.max_board_height ?? 0 }} 板</strong>
            </div>
            <div class="metric-card">
              <span>北向资金</span>
              <strong>{{ formatNumber(emotion?.north_net_inflow) }}</strong>
            </div>
            <div class="metric-card">
              <span>市场红盘率</span>
              <strong>{{ marketBreadth }}%</strong>
            </div>
            <div class="metric-card">
              <span>触板家数</span>
              <strong>{{ emotion?.touched_limit_up ?? 0 }}</strong>
            </div>
            <div class="metric-card">
              <span>炸板家数</span>
              <strong>{{ emotion?.broken_limit_up ?? 0 }}</strong>
            </div>
          </div>
        </div>
      </section>

      <section class="panel side-panel">
        <div class="panel-title">
          <h2>异动提醒</h2>
          <span>{{ alerts.length }} 条规则</span>
        </div>
        <form class="alert-form" @submit.prevent="submitAlert">
          <input v-model="alertForm.ts_code" placeholder="股票代码，例如 600519.SH" />
          <input v-model="alertForm.stock_name" placeholder="股票名称，可选" />
          <input v-model="alertForm.target_price" placeholder="目标价" type="number" step="0.01" />
          <div class="form-row">
            <select v-model="alertForm.direction">
              <option value="gte">涨到提醒</option>
              <option value="lte">跌到提醒</option>
            </select>
            <select v-model="alertForm.channel">
              <option value="log">日志</option>
              <option value="pushdeer">PushDeer</option>
              <option value="bark">Bark</option>
              <option value="wecom">企业微信</option>
            </select>
          </div>
          <button type="submit">新增预警</button>
        </form>
        <div class="alert-list">
          <article v-for="rule in alerts.slice(0, 6)" :key="rule.id" class="alert-card">
            <strong>{{ rule.stock_name || rule.ts_code }}</strong>
            <p>{{ rule.direction === "gte" ? "涨到" : "跌到" }} {{ Number(rule.target_price).toFixed(2) }}</p>
            <span>渠道: {{ rule.channel }}</span>
          </article>
        </div>
      </section>

      <section class="panel wide-panel">
        <div class="panel-title">
          <h2>连板龙头追踪</h2>
          <span>{{ boardLeaders.items.length }} 只</span>
        </div>
        <div class="topic-grid">
          <article v-for="item in boardLeaders.items" :key="item.ts_code" class="topic-card">
            <p class="topic-source">{{ item.ts_code }}</p>
            <strong>{{ item.name }}</strong>
            <p>{{ item.board_height }} 连板 · {{ item.is_limit_up ? "当前封板" : item.touched_limit_up ? "盘中触板" : "观察中" }}</p>
            <span :class="item.pct_change >= 0 ? 'rise' : 'fall'">
              {{ item.pct_change > 0 ? "+" : "" }}{{ item.pct_change.toFixed(2) }}%
            </span>
          </article>
        </div>
      </section>

      <section class="panel wide-panel">
        <div class="panel-title">
          <h2>每日重点榜单</h2>
          <span>{{ leaderboardTitle(topMovers.turnover_top10) }}</span>
        </div>
        <div class="rank-grid">
          <div class="rank-card">
            <h3>换手率 Top10</h3>
            <ul>
              <li v-for="item in topMovers.turnover_top10" :key="`turnover-${item.ts_code}`">
                <span>{{ item.name }}</span>
                <strong>{{ formatNumber(item.value) }}</strong>
              </li>
            </ul>
          </div>
          <div class="rank-card">
            <h3>主力净流入 Top10</h3>
            <ul>
              <li v-for="item in topMovers.inflow_top10" :key="`inflow-${item.ts_code}`">
                <span>{{ item.name }}</span>
                <strong>{{ formatNumber(item.value) }}</strong>
              </li>
            </ul>
          </div>
          <div class="rank-card">
            <h3>缩量上涨 Top10</h3>
            <ul>
              <li v-for="item in topMovers.shrink_volume_risers" :key="`shrink-${item.ts_code}`">
                <span>{{ item.name }}</span>
                <strong>{{ item.pct_change.toFixed(2) }}%</strong>
              </li>
            </ul>
          </div>
          <div class="rank-card">
            <h3>放量上涨 Top10</h3>
            <ul>
              <li v-for="item in topMovers.breakout_volume_risers" :key="`breakout-${item.ts_code}`">
                <span>{{ item.name }}</span>
                <strong>{{ formatNumber(item.value ?? item.price) }}</strong>
              </li>
            </ul>
          </div>
        </div>
      </section>

      <section class="panel wide-panel">
        <div class="panel-title">
          <h2>热点题材抓取</h2>
          <span>{{ hotTopics.length }} 条</span>
        </div>
        <div class="topic-grid">
          <article v-for="topic in hotTopics" :key="`${topic.source}-${topic.title}`" class="topic-card">
            <p class="topic-source">{{ topic.source }}</p>
            <strong>{{ topic.title }}</strong>
            <p>{{ topic.summary || "公开资讯热度聚合结果" }}</p>
            <span>{{ topic.category || "未分类" }} · 热度 {{ formatNumber(topic.heat) }}</span>
          </article>
        </div>
      </section>

      <section class="panel wide-panel">
        <div class="panel-title">
          <h2>热点趋势榜</h2>
          <span>{{ trendingTopics.length }} 条</span>
        </div>
        <div class="topic-grid">
          <article v-for="topic in trendingTopics" :key="`trend-${topic.title}`" class="topic-card">
            <p class="topic-source">{{ topic.source }}</p>
            <strong>{{ topic.title }}</strong>
            <p>{{ topic.category || "未分类" }} · 最近窗口提及 {{ topic.mention_count || 1 }} 次</p>
            <span>趋势分 {{ formatNumber(topic.trend_score) }}</span>
          </article>
        </div>
      </section>
    </main>
  </div>
</template>

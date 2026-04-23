# A股情绪雷达系统

基于你提供的《工程可执行版 PRD + 技术设计文档》落地的首版工程，核心目标是把 A 股市场的实时行情、情绪指标、热点题材和价格预警做成一个可自部署的网页系统。

## 已实现能力

- 准实时行情采集骨架：默认接入 `AkShare`，异常时自动降级到 Mock 数据，便于本地演示和联调。
- 情绪指标计算：上涨/下跌家数、涨跌停、炸板率、连板高度、北向资金和综合情绪分。
- 连板状态跟踪：新增持久化状态表，跟踪触板、炸板、连板高度与盘中触板次数。
- 价格预警：支持新增目标价规则，并预留 `PushDeer`、`Bark`、企业微信 Webhook 通知。
- 热点题材抓取：内置公开资讯热榜抓取骨架，并加了随机 `User-Agent` 与低频拉取策略。
- 热点趋势榜：对最近窗口内的题材进行去重、计数与趋势分排序。
- 接口层：`REST API + WebSocket`。
- 前端大屏：实时行情流、情绪仪表盘、连板龙头、异动提醒、热点题材、趋势榜、Top10 榜单。
- 部署：`Docker Compose` 一键启动。

## 目录结构

```text
backend/   FastAPI 后端
frontend/  Vue3 + Vite 前端
docker-compose.yml
```

## 快速启动

### 1. Docker 启动

```bash
docker compose up --build
```

启动后访问：

- 前端：`http://localhost:8080`
- 后端 API：`http://localhost:8000/api`
- 健康检查：`http://localhost:8000/api/health`

### 2. 本地演示模式

这是最适合你当前直接看效果的方式，不依赖 PostgreSQL 和 Redis，默认使用：

- 本地 `SQLite`
- 内存缓存
- `Mock` 行情数据
- 自动预置演示预警和演示热点数据

后端：

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

前端：

```bash
cd frontend
npm install
npm run dev
```

然后访问：

- 前端：`http://localhost:5173`
- 后端：`http://localhost:8000/api`
- 健康检查：`http://localhost:8000/api/health`

### 3. 本地开发

如果你后续要切回真实依赖模式，再在 `backend/.env` 中覆盖这些变量：

```env
DEMO_MODE=false
USE_MOCK_DATA=false
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/a_share_radar
REDIS_URL=redis://localhost:6379/0
```

后端高级模式：

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

前端：

```bash
cd frontend
npm install
npm run dev
```

## 关键接口

- `GET /api/emotion/latest`：获取最新情绪指标
- `GET /api/market/overview`：获取市场概览
- `GET /api/market/top-movers`：获取换手率/资金流/缩量上涨/放量上涨榜单
- `GET /api/market/live`：获取实时行情样本流
- `GET /api/market/board-leaders`：获取连板龙头与触板个股
- `GET /api/topics/hot`：获取热点题材
- `GET /api/topics/trending`：获取热点趋势榜
- `GET /api/alerts`：查询预警规则
- `POST /api/alerts`：新增价格预警
- `WS /api/ws/emotion`：订阅情绪实时推送

## 设计说明

- 过滤逻辑：默认排除 `ST` 股票和上市 15 天内新股。
- 缓存策略：行情与情绪数据同时写入 Redis Key 和 Stream，方便后续扩展消费者。
- 演示模式：默认切到 `SQLite + 内存缓存 + Mock 数据`，方便本地零依赖启动。
- 降级策略：AkShare 或热点接口失败时，系统仍可用 Mock 数据保障前端演示与链路验证。
- 数据库存储：行情快照、情绪指标、热点题材、价格预警、个股情绪状态都已建表。

## 后续建议

- 增加真正的连板高度状态表，按交易日追踪涨停连板。
- 接入更多 A 股异动指标，如封单金额、板块强度、龙头股溢价率。
- 将热点抓取拆为独立采集器，加入代理池和更细的限频逻辑。
- 补充单元测试、E2E 测试与历史回放页面。

## 免责声明

本项目仅供学习、研究与工程实践交流使用，不构成任何投资建议。

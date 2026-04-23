from __future__ import annotations

from dataclasses import dataclass

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.alert_service import AlertService
from app.services.demo_seed import DemoSeedService
from app.services.emotion_service import EmotionService
from app.services.market_data import build_provider
from app.services.notify import NotificationService
from app.services.scheduler import SchedulerService
from app.services.state_tracker import StateTrackerService
from app.services.store import InMemoryRedis, RuntimeStore
from app.services.topic_service import TopicService
from app.ws.manager import ConnectionManager


@dataclass
class AppContainer:
    store: RuntimeStore
    emotion_service: EmotionService
    alert_service: AlertService
    demo_seed_service: DemoSeedService
    scheduler_service: SchedulerService
    websocket_manager: ConnectionManager


container: AppContainer | None = None


def build_container() -> AppContainer:
    settings = get_settings()
    redis_client = build_cache_client(settings.redis_url)
    store = RuntimeStore(redis_client)
    websocket_manager = ConnectionManager()
    emotion_service = EmotionService()
    notifier = NotificationService()
    alert_service = AlertService(notifier)
    demo_seed_service = DemoSeedService(SessionLocal)
    state_tracker = StateTrackerService()
    topic_service = TopicService()
    scheduler_service = SchedulerService(
        session_factory=SessionLocal,
        provider=build_provider(),
        store=store,
        emotion_service=emotion_service,
        alert_service=alert_service,
        state_tracker=state_tracker,
        topic_service=topic_service,
        websocket_manager=websocket_manager,
    )
    return AppContainer(
        store=store,
        emotion_service=emotion_service,
        alert_service=alert_service,
        demo_seed_service=demo_seed_service,
        scheduler_service=scheduler_service,
        websocket_manager=websocket_manager,
    )


def build_cache_client(redis_url: str):
    if redis_url.startswith("memory://"):
        return InMemoryRedis()
    try:
        from redis.asyncio import from_url  # noqa: PLC0415

        return from_url(redis_url, decode_responses=True)
    except Exception:
        return InMemoryRedis()


def get_container() -> AppContainer:
    global container
    if container is None:
        container = build_container()
    return container

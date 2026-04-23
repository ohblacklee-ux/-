from __future__ import annotations

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import HotTopic
from app.db.session import SessionLocal, get_db
from app.schemas.emotion import AlertRuleCreate, AlertRuleRead
from app.services.container import AppContainer, get_container
from app.services.topic_service import TopicService


router = APIRouter()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/emotion/latest")
async def latest_emotion(container: AppContainer = Depends(get_container)):
    return container.store.get_emotion()


@router.get("/market/overview")
async def market_overview(container: AppContainer = Depends(get_container)):
    return container.emotion_service.build_overview(container.store.get_quotes(), container.store.latest_north_flow)


@router.get("/market/top-movers")
async def market_top_movers(container: AppContainer = Depends(get_container)):
    return container.emotion_service.top_movers(container.store.get_quotes())


@router.get("/market/live")
async def market_live(container: AppContainer = Depends(get_container)):
    return container.store.get_quotes()[:60]


@router.get("/market/board-leaders")
async def market_board_leaders(container: AppContainer = Depends(get_container)):
    return container.emotion_service.board_leaders(container.store.get_quotes())


@router.get("/topics/hot")
async def hot_topics(container: AppContainer = Depends(get_container)):
    return container.store.get_hot_topics()


@router.get("/topics/trending")
async def trending_topics(session: AsyncSession = Depends(get_db)):
    service = TopicService()
    return await service.build_trending_topics(session)


@router.get("/alerts", response_model=list[AlertRuleRead])
async def list_alerts(
    session: AsyncSession = Depends(get_db),
    container: AppContainer = Depends(get_container),
):
    return await container.alert_service.list_rules(session)


@router.post("/alerts", response_model=AlertRuleRead)
async def create_alert(
    payload: AlertRuleCreate,
    session: AsyncSession = Depends(get_db),
    container: AppContainer = Depends(get_container),
):
    return await container.alert_service.create_rule(session, payload)


@router.websocket("/ws/emotion")
async def emotion_stream(websocket: WebSocket) -> None:
    container = get_container()
    await container.websocket_manager.connect(websocket, "emotion")
    current = container.store.get_emotion()
    if current:
        await websocket.send_json({"type": "snapshot", "data": current.model_dump(mode="json")})
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await container.websocket_manager.disconnect(websocket, "emotion")


@router.websocket("/ws/market")
async def market_stream(websocket: WebSocket) -> None:
    container = get_container()
    await container.websocket_manager.connect(websocket, "market")
    quotes = container.store.get_quotes()
    if quotes:
        await websocket.send_json(
            {"type": "snapshot", "data": {"quotes": [item.model_dump(mode="json") for item in quotes[:30]]}}
        )
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await container.websocket_manager.disconnect(websocket, "market")

from __future__ import annotations

import asyncio
from collections import defaultdict

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self.connections: dict[str, set[WebSocket]] = defaultdict(set)
        self.lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, topic: str) -> None:
        await websocket.accept()
        async with self.lock:
            self.connections[topic].add(websocket)

    async def disconnect(self, websocket: WebSocket, topic: str) -> None:
        async with self.lock:
            self.connections[topic].discard(websocket)

    async def broadcast_json(self, topic: str, payload: dict) -> None:
        sockets = list(self.connections.get(topic, set()))
        stale: list[WebSocket] = []
        for socket in sockets:
            try:
                await socket.send_json(payload)
            except Exception:  # noqa: BLE001
                stale.append(socket)
        async with self.lock:
            for socket in stale:
                self.connections[topic].discard(socket)

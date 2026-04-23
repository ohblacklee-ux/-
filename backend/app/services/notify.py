from __future__ import annotations

import logging

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.client = httpx.AsyncClient(timeout=10.0)

    async def send(self, title: str, content: str, channel: str = "log") -> None:
        channel = channel.lower()
        if channel == "pushdeer" and self.settings.pushdeer_pushkey:
            await self.client.get(
                "https://api2.pushdeer.com/message/push",
                params={
                    "pushkey": self.settings.pushdeer_pushkey,
                    "text": title,
                    "desp": content,
                },
            )
            return

        if channel == "bark" and self.settings.bark_endpoint:
            await self.client.get(f"{self.settings.bark_endpoint.rstrip('/')}/{title}/{content}")
            return

        if channel == "wecom" and self.settings.wecom_webhook:
            await self.client.post(
                self.settings.wecom_webhook,
                json={"msgtype": "text", "text": {"content": f"{title}\n{content}"}},
            )
            return

        logger.info("Alert notification [%s] %s | %s", channel, title, content)

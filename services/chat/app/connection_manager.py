"""Gerenciador de conexões WebSocket com broadcast via Redis Pub/Sub.

Este é o componente central para a ESCALABILIDADE HORIZONTAL: cada instância
do serviço de chat mantém apenas suas conexões WebSocket locais. Quando uma
mensagem precisa ser entregue, ela é publicada num canal Redis; TODAS as
instâncias recebem (via subscribe) e entregam aos destinatários que estiverem
conectados localmente. Assim, dois usuários em instâncias diferentes (atrás do
load balancer) conseguem conversar normalmente.
"""

import asyncio
import json
from collections import defaultdict

import redis.asyncio as aioredis
from fastapi import WebSocket

from .config import settings

CHANNEL = "chat:messages"


class ConnectionManager:
    def __init__(self) -> None:
        # user_id -> conjunto de WebSockets locais (um usuário pode ter várias abas)
        self.active: dict[int, set[WebSocket]] = defaultdict(set)
        self.redis: aioredis.Redis | None = None
        self.pubsub = None
        self._task: asyncio.Task | None = None

    async def start(self) -> None:
        self.redis = aioredis.from_url(settings.redis_url, decode_responses=True)
        self.pubsub = self.redis.pubsub()
        await self.pubsub.subscribe(CHANNEL)
        self._task = asyncio.create_task(self._listen())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
        if self.pubsub:
            await self.pubsub.unsubscribe(CHANNEL)
            await self.pubsub.aclose()
        if self.redis:
            await self.redis.aclose()

    async def connect(self, user_id: int, ws: WebSocket) -> None:
        await ws.accept()
        self.active[user_id].add(ws)

    def disconnect(self, user_id: int, ws: WebSocket) -> None:
        self.active[user_id].discard(ws)
        if not self.active[user_id]:
            self.active.pop(user_id, None)

    async def publish(self, message: dict, recipients: list[int]) -> None:
        """Publica a mensagem no Redis para que todas as instâncias a entreguem."""
        payload = json.dumps({"message": message, "recipients": recipients})
        await self.redis.publish(CHANNEL, payload)

    async def _listen(self) -> None:
        async for item in self.pubsub.listen():
            if item.get("type") != "message":
                continue
            data = json.loads(item["data"])
            await self._deliver_local(data["message"], data["recipients"])

    async def _deliver_local(self, message: dict, recipients: list[int]) -> None:
        text = json.dumps({"type": "message", "data": message})
        for uid in recipients:
            for ws in list(self.active.get(uid, [])):
                try:
                    await ws.send_text(text)
                except Exception:
                    self.disconnect(uid, ws)


manager = ConnectionManager()

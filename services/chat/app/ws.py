import json
from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from . import database
from .connection_manager import manager
from .security import decode_token

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket, token: str = Query(...)):
    user = decode_token(token)
    if not user:
        await ws.close(code=4001)
        return

    await manager.connect(user["id"], ws)
    try:
        while True:
            raw = await ws.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue

            conv_id = data.get("conversation_id")
            content = (data.get("content") or "").strip()
            if not conv_id or not content:
                continue

            try:
                oid = ObjectId(conv_id)
            except (InvalidId, TypeError):
                continue

            conv = await database.conversations.find_one({"_id": oid})
            if not conv or user["id"] not in conv["members"]:
                continue

            doc = {
                "conversation_id": oid,
                "sender_id": user["id"],
                "sender_username": user["username"],
                "content": content,
                "timestamp": datetime.now(timezone.utc),
            }
            res = await database.messages.insert_one(doc)

            out = {
                "id": str(res.inserted_id),
                "conversation_id": conv_id,
                "sender_id": user["id"],
                "sender_username": user["username"],
                "content": content,
                "timestamp": doc["timestamp"].isoformat(),
            }
            # Publica no Redis -> entregue por todas as instâncias aos membros
            await manager.publish(out, conv["members"])
    except WebSocketDisconnect:
        manager.disconnect(user["id"], ws)
    except Exception:
        manager.disconnect(user["id"], ws)

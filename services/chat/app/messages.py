from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, status

from . import database
from .deps import get_current_user
from .schemas import ConversationCreate

router = APIRouter()


def _to_oid(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "ID inválido")


def serialize_conversation(c: dict) -> dict:
    return {
        "id": str(c["_id"]),
        "type": c["type"],
        "members": c["members"],
        "name": c.get("name"),
    }


def serialize_message(m: dict) -> dict:
    return {
        "id": str(m["_id"]),
        "conversation_id": str(m["conversation_id"]),
        "sender_id": m["sender_id"],
        "sender_username": m["sender_username"],
        "content": m["content"],
        "timestamp": m["timestamp"].isoformat(),
    }


@router.post("/conversations")
async def create_conversation(
    data: ConversationCreate, current=Depends(get_current_user)
):
    members = sorted(set(data.member_ids) | {current["id"]})

    # Conversa 1:1 já existente -> reaproveita (evita duplicatas)
    if data.type == "direct" and len(members) == 2:
        existing = await database.conversations.find_one(
            {"type": "direct", "members": members}
        )
        if existing:
            return serialize_conversation(existing)

    doc = {"type": data.type, "members": members, "name": data.name}
    res = await database.conversations.insert_one(doc)
    doc["_id"] = res.inserted_id
    return serialize_conversation(doc)


@router.get("/conversations")
async def list_conversations(current=Depends(get_current_user)):
    cursor = database.conversations.find({"members": current["id"]})
    return [serialize_conversation(c) async for c in cursor]


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(conversation_id: str, current=Depends(get_current_user)):
    oid = _to_oid(conversation_id)
    conv = await database.conversations.find_one({"_id": oid})
    if not conv or current["id"] not in conv["members"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Sem acesso a esta conversa")
    cursor = database.messages.find({"conversation_id": oid}).sort("timestamp", 1)
    return [serialize_message(m) async for m in cursor]

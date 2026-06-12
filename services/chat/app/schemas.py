from pydantic import BaseModel


class ConversationCreate(BaseModel):
    type: str = "direct"  # "direct" (1:1) ou "group" (1:N)
    member_ids: list[int]
    name: str | None = None

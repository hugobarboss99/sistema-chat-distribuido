from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import messages, ws
from .config import settings
from .connection_manager import manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    await manager.start()
    yield
    await manager.stop()


app = FastAPI(title="Chat Service", lifespan=lifespan)
app.include_router(messages.router)
app.include_router(ws.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "chat", "instance": settings.instance_id}

from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import Base, engine
from .routers import auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Cria as tabelas no startup (didático; em produção use migrations/Alembic)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Auth Service", lifespan=lifespan)
app.include_router(auth.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "auth"}

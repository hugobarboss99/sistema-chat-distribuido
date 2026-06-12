import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from jose import jwt
from mongomock_motor import AsyncMongoMockClient

import app.database as database
from app.config import settings


@pytest_asyncio.fixture
async def client(monkeypatch):
    """Cliente de teste com MongoDB mockado (sem precisar do Mongo real)."""
    mock_db = AsyncMongoMockClient()["chatdb"]
    monkeypatch.setattr(database, "conversations", mock_db["conversations"])
    monkeypatch.setattr(database, "messages", mock_db["messages"])

    # Importado aqui para garantir que usa as coleções já mockadas.
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
def make_token():
    def _make(user_id: int, username: str) -> str:
        return jwt.encode(
            {"sub": str(user_id), "username": username},
            settings.jwt_secret,
            algorithm=settings.jwt_algorithm,
        )

    return _make

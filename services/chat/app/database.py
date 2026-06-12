from motor.motor_asyncio import AsyncIOMotorClient

from .config import settings

client = AsyncIOMotorClient(settings.mongo_url)
db = client[settings.mongo_db]

# Coleções. São acessadas via `database.conversations` em runtime,
# o que facilita substituí-las por mocks nos testes.
conversations = db["conversations"]
messages = db["messages"]

from motor.motor_asyncio import AsyncIOMotorClient
from elasticsearch import AsyncElasticsearch
from app.config import settings

# ── MongoDB ──
mongo_client: AsyncIOMotorClient = None
db = None


async def connect_mongo():
    global mongo_client, db
    mongo_client = AsyncIOMotorClient(settings.MONGO_URI)
    db = mongo_client[settings.MONGO_DB_NAME]
    # Verify connection
    await mongo_client.admin.command("ping")
    print(f"[MongoDB] Connected to '{settings.MONGO_DB_NAME}'")


async def close_mongo():
    global mongo_client
    if mongo_client:
        mongo_client.close()
        print("[MongoDB] Connection closed")


def get_db():
    return db


# ── Elasticsearch ──
es_client: AsyncElasticsearch = None


async def connect_elastic():
    global es_client
    kwargs = {"hosts": [settings.ELASTIC_URL]}
    if settings.ELASTIC_USERNAME and settings.ELASTIC_PASSWORD:
        kwargs["basic_auth"] = (settings.ELASTIC_USERNAME, settings.ELASTIC_PASSWORD)
    es_client = AsyncElasticsearch(**kwargs)
    info = await es_client.info()
    print(f"[Elasticsearch] Connected — cluster: {info['cluster_name']}")


async def close_elastic():
    global es_client
    if es_client:
        await es_client.close()
        print("[Elasticsearch] Connection closed")


def get_es():
    return es_client

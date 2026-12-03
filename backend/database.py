import os
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

_client = None
_db = None


def get_db():
    global _client, _db
    if _db is not None:
        return _db

    mongo_uri = os.getenv("MONGO_URI", "")
    mongo_db = os.getenv("MONGO_DB", "drug_interaction")

    if not mongo_uri or "<db_username>" in mongo_uri or "<db_password>" in mongo_uri:
        print("MongoDB not configured yet — skipping connection.")
        return None

    try:
        _client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
        # Trigger a quick connectivity check
        _client.admin.command("ping")
        _db = _client[mongo_db]
        print("Connected to MongoDB Atlas")
        return _db
    except ConnectionFailure as e:
        print(f"MongoDB connection failed: {e}")
        _db = None
        return None
    except Exception as e:
        print(f"MongoDB error: {e}")
        _db = None
        return None


def get_collection(name: str):
    db = get_db()
    if db is None:
        return None
    return db[name]

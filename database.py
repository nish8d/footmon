"""Single shared MongoDB connection, reused across the ETL and the API.

A MongoClient maintains a connection pool internally, so we create exactly one
client for the whole process and hand out the database handle via get_db().
"""
from pymongo import MongoClient
from pymongo.database import Database

from config import DB_NAME, MONGO_URI

# Created once at import time; reused everywhere.
_client = MongoClient(MONGO_URI)


def get_db() -> Database:
    """Return the shared 'football' database handle."""
    return _client[DB_NAME]

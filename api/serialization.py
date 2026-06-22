"""Convert MongoDB documents into JSON-safe dicts for API responses.

pymongo returns ObjectId and datetime values that FastAPI's JSON encoder cannot
serialise directly, so we convert them here.
"""
from datetime import datetime

from bson import ObjectId


def clean(doc: dict) -> dict:
    """Return a shallow JSON-safe copy of one document."""
    out = {}
    for key, value in doc.items():
        if isinstance(value, ObjectId):
            out[key] = str(value)
        elif isinstance(value, datetime):
            out[key] = value.date().isoformat()  # 'YYYY-MM-DD'
        else:
            out[key] = value
    return out


def clean_all(docs) -> list:
    """Clean an iterable of documents."""
    return [clean(d) for d in docs]

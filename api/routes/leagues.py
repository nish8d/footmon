"""GET /leagues — list all leagues, or fetch one by code.

MongoDB concepts demonstrated here:
  - find()       returns a Cursor (lazy iterator); we pass it straight to clean_all
  - find_one()   returns a single dict or None — never raises an exception itself
  - HTTPException is how FastAPI signals 404 to the client
"""
from fastapi import APIRouter, HTTPException

from api.serialization import clean, clean_all
from database import get_db

router = APIRouter(prefix="/leagues", tags=["leagues"])


@router.get("")
def list_leagues():
    """Return all three leagues."""
    docs = get_db().leagues.find({})
    return clean_all(docs)


@router.get("/{code}")
def get_league(code: str):
    """Return one league by its code, e.g. 'en.1'."""
    doc = get_db().leagues.find_one({"code": code})
    if doc is None:
        raise HTTPException(status_code=404, detail=f"League '{code}' not found")
    return clean(doc)

"""GET /matches — filtered list, or one match by _id.

MongoDB concepts demonstrated here:
  - Building a query dict in Python before passing it to find()
  - $or  — "match team1 OR team2" (no single-field shortcut in Mongo)
  - $gte / $lte — date-range operators stored as BSON ISODate
  - ObjectId — MongoDB's primary key type; must be constructed before querying
  - .sort() / .limit() — cursor methods that chain onto find()
  - $lookup — join a document from another collection (MongoDB's JOIN)
  - $unwind — $lookup always returns an array; $unwind flattens it to one object
"""
from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, Query

from api.serialization import clean, clean_all
from database import get_db

router = APIRouter(prefix="/matches", tags=["matches"])


@router.get("")
def list_matches(
    league: str = Query(None, description="League code, e.g. 'en.1'"),
    season: str = Query(None, description="Season, e.g. '2024-25'"),
    team: str = Query(None, description="Team name (exact match)"),
    date_from: str = Query(None, description="Start date YYYY-MM-DD"),
    date_to: str = Query(None, description="End date YYYY-MM-DD"),
):
    """List matches with optional filters. Returns up to 100 results sorted by date."""
    query = {}

    if league:
        query["league_code"] = league

    if season:
        query["season"] = season

    # $or checks two separate fields — there's no "search any field" shortcut.
    if team:
        query["$or"] = [{"team1": team}, {"team2": team}]

    # Date range: both bounds are optional, so we only add the keys that exist.
    if date_from or date_to:
        date_filter = {}
        if date_from:
            date_filter["$gte"] = datetime.strptime(date_from, "%Y-%m-%d")
        if date_to:
            date_filter["$lte"] = datetime.strptime(date_to, "%Y-%m-%d")
        query["date"] = date_filter

    docs = get_db().matches.find(query).sort("date", 1).limit(100)
    return clean_all(docs)


@router.get("/{id}")
def get_match(id: str):
    """Return one match by its MongoDB _id string, with league details joined in.

    Uses an aggregation pipeline instead of find_one so we can add $lookup:

      $match  — find the single document by _id
      $lookup — join the leagues collection on league_id → _id
                result is always an array, even for one match
      $unwind — flatten ["league": [{...}]] to "league": {...}
      $project — drop the redundant league._id from the joined subdocument
    """
    try:
        oid = ObjectId(id)
    except InvalidId:
        raise HTTPException(status_code=400, detail="Invalid match id")

    pipeline = [
        {"$match": {"_id": oid}},
        # $lookup joins every matching leagues document into an array called "league".
        {"$lookup": {
            "from": "leagues",
            "localField": "league_id",
            "foreignField": "_id",
            "as": "league",
        }},
        # $unwind turns the single-element array into a plain embedded object.
        # Without this, "league" would be [{ "name": "...", ... }] not { "name": "..." }.
        {"$unwind": "$league"},
        # Drop league._id — the caller already has league_id on the match itself.
        {"$project": {"league._id": 0}},
    ]

    results = list(get_db().matches.aggregate(pipeline))
    if not results:
        raise HTTPException(status_code=404, detail="Match not found")
    return clean(results[0])

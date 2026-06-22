"""Load stage of the ETL: write leagues and matches into MongoDB."""
from pymongo import ASCENDING

from database import get_db
from etl.loader import LEAGUE_META, load_all


def upsert_leagues() -> dict:
    """Insert/update one document per league. Returns {code: _id}."""
    db = get_db()
    league_ids = {}
    for code, meta in LEAGUE_META.items():
        # Upsert by 'code' so re-runs never create duplicate league documents.
        db.leagues.update_one(
            {"code": code},
            {"$set": {"code": code, "name": meta["name"], "country": meta["country"]}},
            upsert=True,
        )
        league_ids[code] = db.leagues.find_one({"code": code})["_id"]
    return league_ids


def insert_matches(matches: list, league_ids: dict) -> int:
    """Stamp each match with its league_id, then bulk-insert. Returns count inserted."""
    if not matches:
        return 0
    for m in matches:
        m["league_id"] = league_ids[m["league_code"]]
    result = get_db().matches.insert_many(matches)
    return len(result.inserted_ids)


def create_indexes() -> None:
    """Create the indexes that back our API's query patterns."""
    matches = get_db().matches
    matches.create_index([("league_code", ASCENDING), ("season", ASCENDING)])
    matches.create_index([("team1", ASCENDING)])
    matches.create_index([("team2", ASCENDING)])
    matches.create_index([("date", ASCENDING)])


def run_etl() -> dict:
    """Full load: upsert leagues, insert all matches, build indexes."""
    league_ids = upsert_leagues()
    matches = load_all("data")
    inserted = insert_matches(matches, league_ids)
    create_indexes()
    return {"leagues": len(league_ids), "matches": inserted}

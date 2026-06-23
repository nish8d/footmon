"""GET /stats — aggregation-powered endpoints.

MongoDB concepts demonstrated here:
  - $match    — filter stage (equivalent to a WHERE clause)
  - $group    — group documents by a key and accumulate values
  - $sum      — accumulator: add 1 (or a field value) per document in the group
  - $cond     — conditional expression: [$cond: [condition, if_true, if_false]]
  - $arrayElemAt — extract one element from an array by index
  - $sort     — sort stage (works on computed fields, unlike .sort() on a cursor)
  - $project  — reshape the output document

Standings quirk: each match has TWO teams, but $group groups by ONE key.
Solution: run two separate pipelines — one from team1's (home) perspective,
one from team2's (away) perspective — then merge the totals in Python.
"""
from fastapi import APIRouter, Query

from api.serialization import clean_all
from database import get_db

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("/standings")
def standings(
    league: str = Query(..., description="League code, e.g. 'en.1'"),
    season: str = Query(..., description="Season, e.g. '2024-25'"),
):
    """League table: points, wins, draws, losses, GF, GA, GD.

    Two aggregation pipelines feed one Python merge step:
      1. Home pipeline  — groups by team1, indexes ft score as [scored=0, conceded=1]
      2. Away pipeline  — groups by team2, indexes ft score as [scored=1, conceded=0]

    This is a real-world MongoDB pattern: sometimes one pipeline is not enough,
    and combining two pipelines + a Python reduce is cleaner than a giant $facet.
    """
    db = get_db()

    # Only include matches that have a full-time score recorded.
    base_filter = {
        "league_code": league,
        "season": season,
        "score.ft": {"$ne": None},
    }

    def perspective_pipeline(team_field: str, scored: int, conceded: int) -> list:
        """Return a pipeline that computes results from one team's point of view.

        scored / conceded are indexes into the score.ft array [home, away].
        Home team: scored=0, conceded=1
        Away team: scored=1, conceded=0
        """
        return [
            {"$match": base_filter},
            {"$group": {
                "_id": f"${team_field}",
                "played": {"$sum": 1},
                # $cond is [condition, value_if_true, value_if_false]
                "wins": {"$sum": {"$cond": [
                    {"$gt": [
                        {"$arrayElemAt": ["$score.ft", scored]},
                        {"$arrayElemAt": ["$score.ft", conceded]},
                    ]}, 1, 0,
                ]}},
                "draws": {"$sum": {"$cond": [
                    {"$eq": [
                        {"$arrayElemAt": ["$score.ft", scored]},
                        {"$arrayElemAt": ["$score.ft", conceded]},
                    ]}, 1, 0,
                ]}},
                "losses": {"$sum": {"$cond": [
                    {"$lt": [
                        {"$arrayElemAt": ["$score.ft", scored]},
                        {"$arrayElemAt": ["$score.ft", conceded]},
                    ]}, 1, 0,
                ]}},
                "gf": {"$sum": {"$arrayElemAt": ["$score.ft", scored]}},
                "ga": {"$sum": {"$arrayElemAt": ["$score.ft", conceded]}},
            }},
        ]

    home_rows = list(db.matches.aggregate(perspective_pipeline("team1", scored=0, conceded=1)))
    away_rows = list(db.matches.aggregate(perspective_pipeline("team2", scored=1, conceded=0)))

    # Merge: add home totals and away totals together per team.
    totals: dict[str, dict] = {}
    for row in home_rows + away_rows:
        team = row["_id"]
        if team not in totals:
            totals[team] = {"team": team, "played": 0, "wins": 0, "draws": 0, "losses": 0, "gf": 0, "ga": 0}
        for key in ("played", "wins", "draws", "losses", "gf", "ga"):
            totals[team][key] += row[key]

    # Compute derived columns and sort: points desc, GD desc, GF desc (standard tiebreakers).
    table = []
    for row in totals.values():
        row["points"] = row["wins"] * 3 + row["draws"]
        row["gd"] = row["gf"] - row["ga"]
        table.append(row)

    table.sort(key=lambda r: (-r["points"], -r["gd"], -r["gf"]))
    return table


@router.get("/head-to-head")
def head_to_head(
    team1: str = Query(..., description="First team name (exact)"),
    team2: str = Query(..., description="Second team name (exact)"),
):
    """All matches between two teams, regardless of home/away order.

    $or lets us match either direction: (team1 vs team2) OR (team2 vs team1).
    $project keeps the response tidy — only the fields that matter for this view.
    """
    db = get_db()
    pipeline = [
        {"$match": {"$or": [
            {"team1": team1, "team2": team2},
            {"team1": team2, "team2": team1},
        ]}},
        {"$sort": {"date": 1}},
        {"$project": {
            "league_code": 1,
            "season": 1,
            "date": 1,
            "team1": 1,
            "team2": 1,
            "score": 1,
        }},
    ]
    docs = list(db.matches.aggregate(pipeline))
    return clean_all(docs)

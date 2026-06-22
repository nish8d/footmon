"""Extract + Transform stage of the ETL.

Reads the openfootball JSON files under data/ and normalises every match into a
single canonical shape. This module knows nothing about MongoDB.
"""
import json
import os
import re
from datetime import datetime

# Static reference data for the three leagues we ingest.
LEAGUE_META = {
    "en.1": {"name": "English Premier League", "country": "England"},
    "es.1": {"name": "La Liga", "country": "Spain"},
    "uefa.cl": {"name": "UEFA Champions League", "country": "Europe"},
}

# Matches a trailing country code like " (ENG)" or " (GER)" on UEFA team names.
_COUNTRY_CODE = re.compile(r"\s*\([A-Z]{3}\)\s*$")


def strip_country_code(team: str) -> str:
    """'Liverpool FC (ENG)' -> 'Liverpool FC'. Leaves domestic names unchanged."""
    return _COUNTRY_CODE.sub("", team).strip()


def normalise_score(raw) -> dict:
    """Normalise the three score shapes found in the source data into one shape.

    Source variants:
      - dict:  {"ht": [..], "ft": [..]}  (may also have "et"/"p")  -> used as-is
      - list:  [home, away]              -> treated as the full-time score, ht unknown
      - None / missing                   -> all None (postponed/abandoned match)

    Always returns {"ht", "ft", "et", "p"} where each value is a 2-element list or None.
    """
    if isinstance(raw, dict):
        return {
            "ht": raw.get("ht"),
            "ft": raw.get("ft"),
            "et": raw.get("et"),
            "p": raw.get("p"),
        }
    if isinstance(raw, list):
        # A bare list is the full-time result; half-time is unknown.
        return {"ht": None, "ft": raw, "et": None, "p": None}
    # None or any unexpected type -> no score recorded.
    return {"ht": None, "ft": None, "et": None, "p": None}


def _parse_date(value):
    """'2024-08-16' -> datetime. Returns None if absent or unparseable."""
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except (ValueError, TypeError):
        return None


def transform_match(raw: dict, league_code: str, season: str) -> dict:
    """Turn one raw match dict into the canonical shape (without league_id)."""
    return {
        "league_code": league_code,
        "season": season,
        "round": raw.get("round"),
        "date": _parse_date(raw.get("date")),
        "time": raw.get("time"),
        "team1": strip_country_code(raw.get("team1", "")),
        "team2": strip_country_code(raw.get("team2", "")),
        "score": normalise_score(raw.get("score")),
    }


def load_all(data_dir: str = "data") -> list[dict]:
    """Walk data/<season>/<code>.json and return every transformed match."""
    matches = []
    for season in sorted(os.listdir(data_dir)):
        season_path = os.path.join(data_dir, season)
        if not os.path.isdir(season_path):
            continue
        for filename in sorted(os.listdir(season_path)):
            if not filename.endswith(".json"):
                continue
            league_code = filename[: -len(".json")]  # 'en.1.json' -> 'en.1'
            if league_code not in LEAGUE_META:
                continue
            with open(os.path.join(season_path, filename)) as f:
                data = json.load(f)
            for raw in data.get("matches", []):
                matches.append(transform_match(raw, league_code, season))
    return matches

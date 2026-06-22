"""Reset the database: drop both collections and reload everything from data/.

Safe to run any number of times. Usage:  python3 seed.py
"""
from database import get_db
from etl.db import run_etl


def seed() -> dict:
    db = get_db()
    db.matches.drop()
    db.leagues.drop()
    summary = run_etl()
    return summary


if __name__ == "__main__":
    result = seed()
    print(f"Seeded: {result['leagues']} leagues, {result['matches']} matches")

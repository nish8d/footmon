"""FastAPI application entry point."""
from fastapi import FastAPI

from api.routes import leagues, matches, stats

app = FastAPI(title="Football Data API", version="1.0.0")

app.include_router(leagues.router)
app.include_router(matches.router)
app.include_router(stats.router)


@app.get("/")
def root():
    return {"status": "ok", "docs": "/docs"}

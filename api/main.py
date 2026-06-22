"""FastAPI application entry point. Routers are mounted as they are built."""
from fastapi import FastAPI

app = FastAPI(title="Football Data API", version="1.0.0")


@app.get("/")
def root():
    return {"status": "ok", "docs": "/docs"}

# Routers added in later tasks:
#   from api.routes import leagues, matches, stats
#   app.include_router(leagues.router)
#   app.include_router(matches.router)
#   app.include_router(stats.router)

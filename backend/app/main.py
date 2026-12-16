from datetime import UTC, datetime

from fastapi import FastAPI

from app.forecast import upcoming

app = FastAPI(title="Fixturecast")

LEAGUES = {
    "ENG": "Premier League",
    "ESP": "La Liga",
    "GER": "Bundesliga",
    "ITA": "Serie A",
    "FRA": "Ligue 1",
}


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/leagues")
def leagues() -> dict[str, str]:
    return LEAGUES


@app.get("/api/predictions")
def predictions():
    return upcoming(datetime.now(UTC))

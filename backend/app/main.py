from datetime import UTC, datetime

import polars as pl
from fastapi import FastAPI

from app.forecast import upcoming
from app.history import ROOT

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


@app.get("/api/results")
def results():
    """Read previously scored fixtures without fetching or changing any scores."""
    path = ROOT / "scores.parquet"
    if not path.exists():
        return []
    return pl.read_parquet(
        path,
        columns=[
            "league", "home", "away", "kickoff", "probabilities", "score", "correct"
        ],
    ).sort("kickoff", descending=True).to_dicts()

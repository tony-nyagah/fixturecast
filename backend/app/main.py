from datetime import UTC, datetime

import polars as pl
from fastapi import FastAPI

from app.forecast import upcoming
from app.history import ROOT
from app.refresh import lifespan
from app.score import first_picks, key, snapshots

app = FastAPI(title="Fixturecast", lifespan=lifespan)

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
    return (
        pl.read_parquet(
            path,
            columns=[
                "league",
                "home",
                "away",
                "kickoff",
                "probabilities",
                "score",
                "correct",
            ],
        )
        .sort("kickoff", descending=True)
        .to_dicts()
    )


@app.get("/api/scoreboard")
def scoreboard():
    """Summarize the original picks even after they leave the upcoming feed."""
    now = datetime.now(UTC)
    scored = results()
    completed = {key(match) for match in scored}
    remaining = [
        match
        for fixture, match in first_picks(snapshots()).items()
        if fixture not in completed
    ]
    future = sorted(
        (m for m in remaining if datetime.fromisoformat(m["kickoff"]) > now),
        key=lambda m: datetime.fromisoformat(m["kickoff"]),
    )
    return {
        "results": scored,
        "upcoming": len(future),
        "pending": len(remaining) - len(future),
        "next": future[0] if future else None,
    }

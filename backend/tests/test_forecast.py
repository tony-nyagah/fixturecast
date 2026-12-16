from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app import forecast
from app.history import checked
from app.main import app

NOW = datetime(2026, 12, 16, tzinfo=UTC)
DATA = checked(
    b"Div,Date,HomeTeam,AwayTeam,FTHG,FTAG\nE0,10/12/26,Tottenham,Man United,1,1",
    2026,
    "E0",
)


def fixture(days=1, **changes):
    return {
        "DateUtc": (NOW + timedelta(days=days)).isoformat(),
        "HomeTeam": "Man Utd",
        "AwayTeam": "Spurs",
        "HomeTeamScore": None,
        "AwayTeamScore": None,
    } | changes


def test_future_unplayed_only():
    rows = [
        fixture(-1),
        fixture(0),
        fixture(7),
        fixture(HomeTeamScore=0),
        fixture(),
        fixture(HomeTeam="Spurs", AwayTeam="Man Utd"),
    ]
    result = forecast.predict(DATA, {"ENG": rows}, NOW)
    (match,) = result["matches"]
    assert match["home"] == "Man United"
    assert match["away"] == "Tottenham"
    assert sum(match["probabilities"]) == pytest.approx(1)


def test_unmapped_club():
    with pytest.raises(ValueError, match="aliases"):
        forecast.predict(DATA, {"ENG": [fixture(HomeTeam="Wrong")]}, NOW)


def test_archive_and_expiry(tmp_path, monkeypatch):
    monkeypatch.setattr(forecast, "ARCHIVE", tmp_path)
    snapshot = forecast.predict(DATA, {"ENG": [fixture()]}, NOW)
    forecast.save(snapshot, tmp_path)
    assert forecast.upcoming(NOW) == snapshot
    assert not forecast.upcoming(NOW + timedelta(days=1))["matches"]
    assert (
        TestClient(app).get("/api/predictions").json()["generated"] == NOW.isoformat()
    )


def test_scoring_uses_first_snapshot_once():
    from app.score import evaluate

    first = forecast.predict(DATA, {"ENG": [fixture()]}, NOW)
    later = forecast.predict(DATA, {"ENG": [fixture()]}, NOW + timedelta(hours=1))
    final = {
        ("ENG", (NOW + timedelta(days=1)).date(), "Man United", "Tottenham"): (2, 1)
    }
    (row,) = evaluate([later, first], final)
    assert row["generated"] == first["generated"]
    assert row["score"] == "2-1"
    assert not evaluate([first], {})

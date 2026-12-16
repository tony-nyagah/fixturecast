from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_leagues():
    response = client.get("/api/leagues")
    assert response.status_code == 200
    assert set(response.json()) == {"ENG", "ESP", "GER", "ITA", "FRA"}


def test_results_read_only(tmp_path, monkeypatch):
    import polars as pl

    from app import main

    monkeypatch.setattr(main, "ROOT", tmp_path)
    assert client.get("/api/results").json() == []
    match = {
        "league": "ENG",
        "home": "A",
        "away": "B",
        "kickoff": "2026-01-01T13:00:00+00:00",
        "probabilities": [0.6, 0.2, 0.2],
        "score": "2-0",
        "correct": True,
    }
    pl.DataFrame([{**match, "log_loss": 0.5}]).write_parquet(
        tmp_path / "scores.parquet"
    )
    assert client.get("/api/results").json() == [match]


def test_scoreboard(monkeypatch):
    from app import main

    past = {
        "league": "ENG",
        "home": "A",
        "away": "B",
        "kickoff": "2005-04-05T12:00:00Z",
    }
    future = {**past, "kickoff": "2099-01-01T15:00:00Z"}
    sample = [{"generated": "2004-01-01T00:00:00Z", "matches": [past, future]}]
    monkeypatch.setattr(main, "snapshots", lambda: sample)
    monkeypatch.setattr(main, "results", list)
    board = client.get("/api/scoreboard").json()
    assert board["pending"] == board["upcoming"] == 1
    assert board["next"]["home"] == "A"
    monkeypatch.setattr(main, "results", lambda: [past])
    assert client.get("/api/scoreboard").json()["pending"] == 0

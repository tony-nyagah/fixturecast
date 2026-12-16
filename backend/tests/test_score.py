from datetime import UTC, datetime

import polars as pl
import pytest

from app import score

MATCH = {
    "league": "ENG",
    "kickoff": "2026-12-18T20:00:00+00:00",
    "home": "A",
    "away": "B",
    "probabilities": [0.2, 0.3, 0.5],
}
ARCHIVE = [{"generated": "2026-12-16T08:00:00Z", "matches": [MATCH]}]


def test_refresh_and_score(monkeypatch, tmp_path):
    def source(year, division, refresh):
        assert (year, division, refresh) == (2026, "E0", True)
        return score.checked(
            b"Div,Date,HomeTeam,AwayTeam,FTHG,FTAG\nE0,18/12/26,A,B,0,1", year, division
        )

    monkeypatch.setattr(score, "season", source)
    final = score.results_for(score.first_picks(ARCHIVE), True)
    assert not score.evaluate(ARCHIVE, final, datetime(2026, 12, 17, tzinfo=UTC))
    rows = score.evaluate(ARCHIVE, final, datetime(2026, 12, 19, tzinfo=UTC))
    assert len(rows) == 1 and rows[0]["correct"]
    score.publish(rows, tmp_path)
    score.publish(rows, tmp_path)
    with pytest.raises(ValueError, match="Missing previous"):
        score.publish([], tmp_path)
    assert pl.read_parquet(tmp_path / "scores.parquet")["score"].to_list() == ["0-1"]


def test_after_kickoff_and_reschedule():
    late = {"generated": "2026-12-18T23:30:00+03:00", "matches": [MATCH]}
    assert not score.first_picks([late])
    moved = {**MATCH, "kickoff": "2026-12-20T20:00:00Z"}
    assert not score.evaluate(ARCHIVE, {score.key(moved): (0, 1)})


def test_draw_is_scored():
    (row,) = score.evaluate(ARCHIVE, {score.key(MATCH): (1, 1)})
    assert row["score"] == "1-1" and not row["correct"]

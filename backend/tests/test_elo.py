from datetime import date

import pytest

from app.elo import evaluate, replay
from app.history import parse

DATA = b"""Div,Date,HomeTeam,AwayTeam,FTHG,FTAG
E0,02/09/2025,A,B,1,1
E0,01/09/2025,A,B,0,2
"""


def test_chronological_updates():
    history = replay(parse(DATA, "E0"))
    assert history["home_elo"][0] == history["away_elo"][0] == 1500
    assert history["home_elo"][1] < 1500
    assert history["home_elo"][1] + history["away_elo"][1] == pytest.approx(3000)
    changed = replay(parse(DATA.replace(b"1,1", b"5,0"), "E0"))
    assert changed["home_elo"].equals(history["home_elo"])


def test_cutoff_and_draw():
    history = replay(parse(DATA, "E0"))
    assert evaluate(history, date(2025, 9, 2)).row(-1) == ("ALL", 1, 0, 0)
    with pytest.raises(ValueError):
        evaluate(history, date(2026, 1, 1))

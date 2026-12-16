import pytest

from app import forecast, history


def test_local_only(tmp_path, monkeypatch):
    for module in (forecast, history):
        monkeypatch.setattr(module, "ROOT", tmp_path)
    with pytest.raises(FileNotFoundError, match="2627-E0.csv"):
        history.season(2026, "E0", True)
    with pytest.raises(FileNotFoundError, match="ENG-2026.json"):
        forecast.fetch("ENG", 2026)
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "ENG-2026.json").write_text("[]")
    assert forecast.fetch("ENG", 2026) == []
    (raw / "2627-E0.csv").write_text(
        "Div,Date,HomeTeam,AwayTeam,FTHG,FTAG\nE0,01/09/2026,A,B,2,1\n"
    )
    assert history.season(2026, "E0", True).height == 1

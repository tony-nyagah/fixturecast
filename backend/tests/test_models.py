from math import log

import pytest

from app.benchmark import fold, summary
from app.models import Elo, Goals, outcomes


@pytest.mark.parametrize("model", [Elo(), Goals(), Goals(rho=-0.1)])
def test_probabilities_and_updates(model):
    initial = model.predict("A", "B", 1)
    assert sum(initial) == pytest.approx(1)
    assert min(initial) > 0
    model.update("A", "B", 1, 4, 0)
    assert model.predict("A", "B", 2)[0] > initial[0]


def test_decay_and_expected_score():
    model = Elo(half_life=365)
    model.update("A", "B", 1, 0, 1)
    assert model.rating("A", 366) - 1500 == pytest.approx(
        (model.rating("A", 1) - 1500) / 2
    )
    win, draw, _ = model.predict("A", "B", 366)
    assert win + draw / 2 == pytest.approx(model.expected("A", "B", 366))


def test_low_score_adjustment():
    win, draw, loss = outcomes(1, 1, -0.1)
    assert win == pytest.approx(loss)
    assert draw > outcomes(1, 1)[1]
    assert sum((win, draw, loss)) == pytest.approx(1)


def test_fold_uses_only_prior_results():
    data = {
        2018: [("ENG", "A", "B", 1, 1, 0)],
        2019: [("ENG", "A", "B", 2, 0, 1)],
        2020: [("ENG", "A", "B", 3, 1, 1)],
    }
    expected = Elo()
    expected.update("A", "B", 2, 0, 1)
    result = summary([fold(data, 2020, 1, Elo)])
    assert result["matches"] == 1
    assert result["log_loss"] == pytest.approx(-log(expected.predict("A", "B", 3)[1]))


def test_benchmark_outputs(tmp_path, monkeypatch):
    from datetime import date

    import polars as pl

    from app import benchmark

    rows = [
        (year, league, date(year, 9, 1), "A", "B", 1, 0)
        for year in range(2000, 2025)
        for league in benchmark.DIVISIONS.values()
    ]
    results = tmp_path / "results.parquet"
    pl.DataFrame(
        rows,
        orient="row",
        schema=["season", "league", "date", "home", "away", "hg", "ag"],
    ).write_parquet(results)
    monkeypatch.setattr(benchmark, "ROOT", tmp_path)
    monkeypatch.setattr(benchmark, "RESULTS", results)
    benchmark.main()
    predictions = pl.read_parquet(tmp_path / "forecasts.parquet")
    assert predictions.height == 20
    assert predictions["season"].unique().to_list() == [2024]
    assert predictions["date"].unique().to_list() == [date(2024, 9, 1)]
    assert pl.read_csv(tmp_path / "validation.csv")["matches"].unique().to_list() == [
        20
    ]

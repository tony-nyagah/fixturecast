"""Walk forward one season at a time, choosing parameters by validation log loss."""

from collections import defaultdict
from datetime import date
from functools import partial
from itertools import product
from math import log

import polars as pl

from app.history import DIVISIONS, RESULTS, ROOT
from app.models import Elo, Goals

WINDOWS = (1, 3, 5, 10, 15, 20)
VALIDATION = range(2020, 2024)


def prepare(results):
    seasons = defaultdict(list)
    ordered = results.sort("date", "league", "home", "away")
    for year, league, played, home, away, hg, ag in ordered.select(
        "season", "league", "date", "home", "away", "hg", "ag"
    ).iter_rows():
        seasons[year].append((league, home, away, played.toordinal(), hg, ag))
    for year in range(2000, max(seasons) + 1):
        if {row[0] for row in seasons[year]} != set(DIVISIONS.values()):
            raise ValueError(
                f"Missing league data for {year}. Run app.history --since 2000"
            )
    if max(seasons) < 2024:
        raise ValueError("Need at least one evaluation season after validation")
    return seasons


def fold(seasons, target, window, factory, predictions=None):
    models = defaultdict(factory)
    loss = brier = hits = count = 0
    for year in range(target - window, target + 1):
        for league, home, away, day, hg, ag in seasons[year]:
            model = models[league]
            if year == target:
                p = model.predict(home, away, day)
                result = 0 if hg > ag else 1 if hg == ag else 2
                if predictions is not None:
                    predictions.append(
                        (target, league, date.fromordinal(day), home, away, *p, result)
                    )
                count += 1
                hits += p.index(max(p)) == result
                loss -= log(p[result])
                brier += sum((v - (i == result)) ** 2 for i, v in enumerate(p))
            model.update(home, away, day, hg, ag)
    return {
        "season": target,
        "matches": count,
        "correct": hits,
        "loss": loss,
        "brier": brier,
    }


def summary(rows):
    n = sum(r["matches"] for r in rows)
    return {
        "matches": n,
        "accuracy": sum(r["correct"] for r in rows) / n,
        "log_loss": sum(r["loss"] for r in rows) / n,
        "brier": sum(r["brier"] for r in rows) / n,
    }


def main():
    seasons = prepare(pl.read_parquet(RESULTS))
    trials, scores = [], []

    def choose(name, options):
        candidates = []
        for label, window, factory in options:
            metrics = summary([fold(seasons, y, window, factory) for y in VALIDATION])
            trials.append(dict(model=name, params=label, window=window, **metrics))
            candidates.append((metrics["log_loss"], label, window, factory))
        return min(candidates, key=lambda c: c[0])[1:]

    _, best, _ = choose("window", [("default", w, Elo) for w in WINDOWS])
    tuned = choose(
        "Elo",
        [
            (f"k={k} bonus={b} half_life={d}", best, partial(Elo, k, b, d))
            for k, b, d in product((10, 20, 30), (40, 60, 80), (None, 365, 730))
        ],
    )
    poisson = choose(
        "Poisson",
        [(f"half_life={d}", best, partial(Goals, d)) for d in (120, 365, 730)],
    )
    adjusted = choose(
        "DC correction",
        [
            (f"half_life={d} rho={rho}", best, partial(Goals, d, rho))
            for d, rho in product((120, 365, 730), (-0.1, -0.05, 0))
        ],
    )
    pl.DataFrame(trials).write_csv(ROOT / "validation.csv")
    forecasts = []
    for name, (params, window, factory) in [
        ("Elo baseline", ("default", 2, Elo)),
        ("Elo tuned", tuned),
        ("Poisson", poisson),
        ("DC correction", adjusted),
    ]:
        rows = []
        for year in range(2024, max(seasons) + 1):
            predictions = []
            row = fold(seasons, year, window, factory, predictions)
            forecasts.extend((name, *pred) for pred in predictions)
            rows.append(row)
            scores.append(
                dict(
                    model=name,
                    params=params,
                    window=window,
                    season=str(year),
                    **summary([row]),
                )
            )
        scores.append(
            dict(
                model=name, params=params, window=window, season="all", **summary(rows)
            )
        )
    pl.DataFrame(
        forecasts,
        orient="row",
        schema=[
            "model",
            "season",
            "league",
            "date",
            "home",
            "away",
            "p_home",
            "p_draw",
            "p_away",
            "actual_index",
        ],
    ).write_parquet(ROOT / "forecasts.parquet")
    report = pl.DataFrame(scores)
    report.write_csv(ROOT / "evaluation.csv")
    print(report.filter(pl.col("season") == "all"))


if __name__ == "__main__":
    main()

"""Replay results and evaluate simple Elo picks from a chosen date."""

import argparse
from collections import defaultdict
from datetime import date

import polars as pl

from app.history import RESULTS

HOME_BONUS = 60
K = 20


def replay(results: pl.DataFrame) -> pl.DataFrame:
    ratings = defaultdict(lambda: 1500.0)
    before = []
    ordered = results.sort("date", "league", "home", "away")
    for row in ordered.iter_rows(named=True):
        home = (row["league"], row["home"])
        away = (row["league"], row["away"])
        h, a = ratings[home], ratings[away]
        before.append((h, a))
        # Expected points on a 1 / 0.5 / 0 scale, not a win probability.
        expected = 1 / (1 + 10 ** ((a - h - HOME_BONUS) / 400))
        actual = 0.5 if row["hg"] == row["ag"] else float(row["hg"] > row["ag"])
        change = K * (actual - expected)
        ratings[home] += change
        ratings[away] -= change

    return ordered.hstack(pl.DataFrame(
        before, schema={"home_elo": pl.Float64, "away_elo": pl.Float64}, orient="row"
    ))


def evaluate(history: pl.DataFrame, start: date) -> pl.DataFrame:
    sample = history.filter(pl.col("date") >= start)
    if sample.is_empty():
        raise ValueError("No results on or after the evaluation date")
    pick_home = pl.col("home_elo") + HOME_BONUS >= pl.col("away_elo")
    home_win = pl.col("hg") > pl.col("ag")
    away_win = pl.col("ag") > pl.col("hg")
    correct = pl.when(pick_home).then(home_win).otherwise(away_win)
    metrics = [
        pl.len().alias("matches"),
        correct.sum().alias("elo_correct"),
        home_win.sum().alias("home_correct"),
    ]
    return pl.concat([
        sample.group_by("league").agg(metrics).sort("league"),
        sample.select(pl.lit("ALL").alias("league"), *metrics),
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=date.fromisoformat, help="YYYY-MM-DD")
    args = parser.parse_args()
    history = replay(pl.read_parquet(RESULTS))
    print(evaluate(history, args.start))

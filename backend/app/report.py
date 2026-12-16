"""Export aggregate historical evaluation counts for the standalone UI."""

import json
from collections import defaultdict
from pathlib import Path

import polars as pl

from app.history import ROOT


def summarize(frame):
    counts = defaultdict(lambda: [0, 0, 0.0])
    for row in frame.iter_rows(named=True):
        p = [row["p_home"], row["p_draw"], row["p_away"]]
        best = max(p)
        hit = int(p.index(best) == row["actual_index"])
        band = sum(best >= cutoff for cutoff in (0.5, 0.6, 0.7))
        groups = [("model", row["model"])]
        if row["model"] == "DC correction":
            groups.extend([
                ("league", row["league"]),
                ("band", str(band)),
                ("season", str(row["season"])),
            ])
        for group in groups:
            counts[group][0] += 1
            counts[group][1] += hit
            counts[group][2] += best
    return {
        "through": frame["date"].max().isoformat(),
        "rows": [
            {"group": group, "name": key, "total": n, "hits": hits, "mean": round(s / n, 6)}
            for (group, key), (n, hits, s) in sorted(counts.items())
        ],
    }


if __name__ == "__main__":
    report = summarize(pl.read_parquet(ROOT / "forecasts.parquet"))
    output = Path(__file__).resolve().parents[2] / "frontend/src/backtest.json"
    output.write_text(json.dumps(report, indent=2) + "\n")

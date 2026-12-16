"""Score the first saved forecast per fixture against cached final scores."""

import json
from datetime import datetime
from math import log

import polars as pl

from app.forecast import ARCHIVE, EXAMPLE
from app.history import DIVISIONS, ROOT, checked


def evaluate(snapshots, final):
    seen = set()
    rows = []
    for snapshot in sorted(snapshots, key=lambda s: s["generated"]):
        for match in snapshot["matches"]:
            kickoff = datetime.fromisoformat(match["kickoff"])
            key = (match["league"], kickoff.date(), match["home"], match["away"])
            if key in seen or snapshot["generated"] >= match["kickoff"]:
                continue
            seen.add(key)
            if key not in final:
                continue
            hg, ag = final[key]
            actual = 0 if hg > ag else 1 if hg == ag else 2
            p = match["probabilities"]
            rows.append(
                {
                    **match,
                    "generated": snapshot["generated"],
                    "score": f"{hg}-{ag}",
                    "correct": p.index(max(p)) == actual,
                    "log_loss": -log(max(p[actual], 1e-12)),
                }
            )
    return rows


def main():
    snapshots = [
        json.loads(path.read_text()) for path in [EXAMPLE, *ARCHIVE.glob("*.json")]
    ]
    final = {}
    for file in (ROOT / "raw").glob("????-*.csv"):
        division = file.stem.split("-")[1]
        if division not in DIVISIONS:
            continue
        results = checked(file.read_bytes(), 2000 + int(file.name[:2]), division)
        for r in results.iter_rows(named=True):
            final[(r["league"], r["date"], r["home"], r["away"])] = (r["hg"], r["ag"])
    rows = evaluate(snapshots, final)
    if not rows:
        print("No saved forecasts have matching results yet.")
        return
    scores = pl.DataFrame(rows)
    scores.write_parquet(ROOT / "scores.parquet")
    print(
        scores.select(
            pl.len(),
            pl.col("correct").mean().alias("accuracy"),
            pl.col("log_loss").mean(),
        )
    )


if __name__ == "__main__":
    main()

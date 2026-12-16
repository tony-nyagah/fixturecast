"""Compare first pre-kickoff picks with completed Football-Data matches."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from math import log
from pathlib import Path
from tempfile import NamedTemporaryFile

import polars as pl

from app.forecast import ARCHIVE, EXAMPLE
from app.history import DIVISIONS, ROOT, checked, season

CODES = {league: code for code, league in DIVISIONS.items()}


def snapshots():
    return [json.loads(p.read_text()) for p in [EXAMPLE, *ARCHIVE.glob("*.json")]]


def key(match):
    kickoff = datetime.fromisoformat(match["kickoff"]).astimezone(UTC)
    return match["league"], kickoff.date(), match["home"], match["away"]


def first_picks(archive):
    picks = {}
    for snapshot in sorted(
        archive, key=lambda s: datetime.fromisoformat(s["generated"])
    ):
        generated = snapshot["generated"]
        for match in snapshot["matches"]:
            if datetime.fromisoformat(generated) < datetime.fromisoformat(
                match["kickoff"]
            ):
                picks.setdefault(key(match), {**match, "generated": generated})
    return picks


def evaluate(snapshots, final, now=None):
    rows = []
    for fixture, match in first_picks(snapshots).items():
        if fixture not in final or (
            now and datetime.fromisoformat(match["kickoff"]) >= now
        ):
            continue
        hg, ag = final[fixture]
        actual = 0 if hg > ag else 1 if hg == ag else 2
        p = match["probabilities"]
        rows.append(
            {
                **match,
                "score": f"{hg}-{ag}",
                "correct": p.index(max(p)) == actual,
                "log_loss": -log(max(p[actual], 1e-12)),
            }
        )
    return rows


def results_for(picks, refresh):
    sources = {(d.year - int(d.month < 7), CODES[league]) for league, d, _, _ in picks}
    final = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = []
        for year, division in sorted(sources):
            if refresh:
                jobs.append(pool.submit(season, year, division, True))
            else:
                path = (
                    ROOT
                    / "raw"
                    / f"{year % 100:02}{(year + 1) % 100:02}-{division}.csv"
                )
                if path.exists():
                    jobs.append(pool.submit(checked, path.read_bytes(), year, division))
        for job in jobs:
            for r in job.result().iter_rows(named=True):
                final[(r["league"], r["date"], r["home"], r["away"])] = (
                    r["hg"],
                    r["ag"],
                )
    return final


def publish(rows, folder):
    path = folder / "scores.parquet"
    if path.exists():
        previous = {key(r) for r in pl.read_parquet(path).iter_rows(named=True)}
        if previous - {key(r) for r in rows}:
            raise ValueError(
                "Missing previous results. Keeping the last complete score file."
            )
    if not rows:
        return
    folder.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=folder, delete=False) as tmp:
        pl.DataFrame(rows).write_parquet(tmp)
    Path(tmp.name).replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh", action="store_true", help="Require all local results files before scoring"
    )
    args = parser.parse_args()
    archive = snapshots()
    picks = first_picks(archive)
    final = results_for(picks, args.refresh)
    now = datetime.now(UTC)
    rows = evaluate(archive, final, now)
    publish(rows, ROOT)
    future = sum(datetime.fromisoformat(m["kickoff"]) > now for m in picks.values())
    print(
        f"{len(picks)} forecasts · {future} upcoming · {len(picks) - future - len(rows)} awaiting scores"
    )
    if rows:
        hits = sum(r["correct"] for r in rows)
        print(f"{hits}/{len(rows)} correct ({hits / len(rows):.1%})")


if __name__ == "__main__":
    main()

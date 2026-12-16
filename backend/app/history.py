"""Import completed Football-Data.co.uk results into a local Parquet file."""

import argparse
from pathlib import Path
from urllib.request import urlopen

import polars as pl

DIVISIONS = {"E0": "ENG", "SP1": "ESP", "D1": "GER", "I1": "ITA", "F1": "FRA"}
ROOT = Path(__file__).resolve().parents[1] / "data"
RESULTS = ROOT / "results.parquet"
COLUMNS = ["Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]


def parse(raw: bytes, division: str) -> pl.DataFrame:
    frame = pl.read_csv(raw, columns=COLUMNS, infer_schema=False)
    if frame.is_empty() or not frame["Div"].eq(division).fill_null(False).all():
        raise ValueError(f"Missing or unexpected division for {division}")

    date = pl.col("Date").str.strip_chars()
    matches = frame.select(
        pl.lit(DIVISIONS[division]).alias("league"),
        pl.when(date.str.len_chars() == 10).then(
            date.str.to_date("%d/%m/%Y", strict=False),
        ).otherwise(
            date.str.to_date("%d/%m/%y", strict=False)
        ).alias("date"),
        pl.col("HomeTeam").str.strip_chars().alias("home"),
        pl.col("AwayTeam").str.strip_chars().alias("away"),
        pl.col("FTHG").cast(pl.UInt8).alias("hg"),
        pl.col("FTAG").cast(pl.UInt8).alias("ag"),
    )
    if sum(matches.null_count().row(0)) or matches.filter(
        (pl.col("home") == pl.col("away"))
        | (pl.col("home") == "")
        | (pl.col("away") == "")
        | (pl.col("date").dt.year() < 1990)
    ).height:
        raise ValueError(f"Invalid or incomplete result for {division}")
    return matches


def combine(frames: list[pl.DataFrame]) -> pl.DataFrame:
    results = pl.concat(frames)
    keys = ["date", "league", "home", "away"]
    if results.select(keys).is_duplicated().any():
        raise ValueError("Duplicate match")
    return results.sort(keys)


def season(year: int, division: str, refresh: bool) -> pl.DataFrame:
    code = f"{year % 100:02}{(year + 1) % 100:02}"
    cache = ROOT / "raw" / f"{code}-{division}.csv"
    if cache.exists() and not refresh:
        return parse(cache.read_bytes(), division)
    url = f"https://www.football-data.co.uk/mmz4281/{code}/{division}.csv"
    with urlopen(url, timeout=60) as response:
        raw = response.read()
    matches = parse(raw, division)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(raw)
    return matches


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("years", type=int, nargs="+", help="Season start years")
    parser.add_argument("--refresh", action="store_true", help="Replace cached CSVs")
    args = parser.parse_args()
    frames = [season(y, d, args.refresh) for y in args.years for d in DIVISIONS]
    results = combine(frames)
    tmp = RESULTS.with_suffix(".tmp")
    results.write_parquet(tmp)
    tmp.replace(RESULTS)
    print(results.group_by("league").agg(pl.len(), pl.col("date").max()).sort("league"))


if __name__ == "__main__":
    main()

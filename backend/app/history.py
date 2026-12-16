"""Import completed Football-Data.co.uk results into a local Parquet file."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.request import urlopen

import polars as pl

DIVISIONS = {"E0": "ENG", "SP1": "ESP", "D1": "GER", "I1": "ITA", "F1": "FRA"}
ROOT = Path(__file__).resolve().parents[1] / "data"
RESULTS = ROOT / "results.parquet"
COLUMNS = ["Div", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG"]


def parse(raw: bytes, division: str) -> pl.DataFrame:
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    # Legacy exports sometimes end in comma-only spreadsheet rows.
    lines = [line for line in text.splitlines() if line.strip(" ,\t")]
    frame = pl.read_csv("\n".join(lines).encode(), columns=COLUMNS, infer_schema=False)
    if frame.is_empty() or not frame["Div"].eq(division).fill_null(False).all():
        raise ValueError(f"Missing or unexpected division for {division}")

    date = pl.col("Date").str.strip_chars()
    matches = frame.select(
        pl.lit(DIVISIONS[division]).alias("league"),
        pl.when(date.str.len_chars() == 10)
        .then(
            date.str.to_date("%d/%m/%Y", strict=False),
        )
        .otherwise(date.str.to_date("%d/%m/%y", strict=False))
        .alias("date"),
        pl.col("HomeTeam").str.strip_chars().alias("home"),
        pl.col("AwayTeam").str.strip_chars().alias("away"),
        pl.col("FTHG").cast(pl.UInt8).alias("hg"),
        pl.col("FTAG").cast(pl.UInt8).alias("ag"),
    )
    if (
        sum(matches.null_count().row(0))
        or matches.filter(
            (pl.col("home") == pl.col("away"))
            | (pl.col("home") == "")
            | (pl.col("away") == "")
            | (pl.col("date").dt.year() < 1990)
        ).height
    ):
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
        return checked(cache.read_bytes(), year, division)
    url = f"https://www.football-data.co.uk/mmz4281/{code}/{division}.csv"
    with urlopen(url, timeout=60) as response:
        raw = response.read()
    matches = checked(raw, year, division)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(raw)
    return matches


def checked(raw: bytes, year: int, division: str) -> pl.DataFrame:
    matches = parse(raw, division)
    # The delayed 2019/20 season ran into August.
    if not matches["date"].is_between(date(year, 7, 1), date(year + 1, 8, 31)).all():
        raise ValueError(f"Unexpected dates in {division} {year}")
    if matches.select("home", "away").is_duplicated().any():
        raise ValueError(f"Repeated home/away pairing in {division} {year}")
    appearances = matches.select(
        "date", pl.concat_list("home", "away").alias("team")
    ).explode("team")
    if appearances.is_duplicated().any():
        raise ValueError(f"Club playing twice on one date in {division} {year}")
    return matches.with_columns(pl.lit(year).alias("season"))


def audit(results: pl.DataFrame) -> pl.DataFrame:
    return (
        results.group_by("season", "league")
        .agg(
            pl.len().alias("matches"),
            pl.concat_list("home", "away").explode().n_unique().alias("clubs"),
            pl.col("date").min().alias("first"),
            pl.col("date").max().alias("last"),
        )
        .with_columns(
            (pl.col("clubs") * (pl.col("clubs") - 1) - pl.col("matches")).alias("gap")
        )
        .sort("season", "league")
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("years", type=int, nargs="*", help="Season start years")
    parser.add_argument(
        "--since", type=int, help="First season through the current season"
    )
    parser.add_argument("--refresh", action="store_true", help="Replace cached CSVs")
    args = parser.parse_args()
    today = date.today()
    current = today.year - int(today.month < 7)
    if bool(args.years) == (args.since is not None):
        parser.error("Supply either explicit years or --since YEAR")
    years = args.years or range(args.since, current + 1)
    if not years or min(years) < 2000 or max(years) > current:
        parser.error(f"Choose seasons between 2000 and {current}")
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [
            pool.submit(season, y, d, args.refresh) for y in years for d in DIVISIONS
        ]
        results = combine([job.result() for job in jobs])
    report = audit(results)
    report.write_csv(ROOT / "audit.csv")
    print(report.filter(pl.col("gap") != 0))
    tmp = RESULTS.with_suffix(".tmp")
    results.write_parquet(tmp)
    tmp.replace(RESULTS)
    print(f"{results.height:,} results across {report.height} league seasons")


if __name__ == "__main__":
    main()

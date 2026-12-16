"""Generate and preserve pre-match forecasts for the next seven days."""

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path

import polars as pl

from app.history import DIVISIONS, ROOT, combine, season
from app.models import Goals

FEEDS = {
    "ENG": "epl",
    "GER": "bundesliga",
    "ITA": "serie-a",
    "ESP": "la-liga",
    "FRA": "ligue-1",
}
ALIASES = {
    "Spurs": "Tottenham",
    "Man Utd": "Man United",
    "Internazionale": "Inter",
    "AJ Auxerre": "Auxerre",
    "AS Monaco": "Monaco",
    "Angers SCO": "Angers",
    "ESTAC Troyes": "Troyes",
    "FC Lorient": "Lorient",
    "Havre Athletic Club": "Le Havre",
    "LOSC Lille": "Lille",
    "Le Mans FC": "Le Mans",
    "OGC Nice": "Nice",
    "Olympique Lyonnais": "Lyon",
    "Olympique de Marseille": "Marseille",
    "Paris Saint-Germain": "Paris SG",
    "RC Lens": "Lens",
    "RC Strasbourg Alsace": "Strasbourg",
    "Stade Brestois 29": "Brest",
    "Stade Rennais FC": "Rennes",
    "Toulouse FC": "Toulouse",
    "Athletic Club": "Ath Bilbao",
    "Atlético de Madrid": "Ath Madrid",
    "CA Osasuna": "Osasuna",
    "Deportivo Alavés": "Alaves",
    "Elche CF": "Elche",
    "FC Barcelona": "Barcelona",
    "Getafe CF": "Getafe",
    "Levante UD": "Levante",
    "Málaga CF": "Malaga",
    "R. Racing Club": "Santander",
    "RC Deportivo": "La Coruna",
    "RCD Espanyol de Barcelona": "Espanol",
    "Rayo Vallecano": "Vallecano",
    "Real Betis": "Betis",
    "Real Sociedad": "Sociedad",
    "Sevilla FC": "Sevilla",
    "Valencia CF": "Valencia",
    "Villarreal CF": "Villarreal",
    "1. FC Köln": "FC Koln",
    "1. FC Union Berlin": "Union Berlin",
    "1. FSV Mainz 05": "Mainz",
    "Bayer 04 Leverkusen": "Leverkusen",
    "Borussia Dortmund": "Dortmund",
    "Borussia Mönchengladbach": "M'gladbach",
    "Eintracht Frankfurt": "Ein Frankfurt",
    "FC Augsburg": "Augsburg",
    "FC Bayern München": "Bayern Munich",
    "FC Schalke 04": "Schalke 04",
    "Hamburger SV": "Hamburg",
    "SC Paderborn 07": "Paderborn",
    "SV Elversberg": "Elversberg",
    "SV Werder Bremen": "Werder Bremen",
    "Sport-Club Freiburg": "Freiburg",
    "TSG Hoffenheim": "Hoffenheim",
    "VfB Stuttgart": "Stuttgart",
}
ARCHIVE = ROOT / "snapshots"
EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "2026-12-16.json"


def fetch(league, year):
    url = f"https://fixturedownload.com/feed/json/{FEEDS[league]}-{year}"
    return json.loads(
        subprocess.check_output(
            ["curl", "-fsSL", "--max-time", "60", "--retry", "2", url]
        )
    )


def predict(results, schedules, now):
    year = now.year - int(now.month < 7)
    end = now + timedelta(days=7)
    matches = []
    for league, fixtures in schedules.items():
        if not fixtures:
            raise ValueError(f"Empty schedule for {league}")
        past = results.filter(
            (pl.col("league") == league)
            & pl.col("season").is_between(year - 20, year)
            & (pl.col("date") < now.date())
        ).sort("date")
        model = Goals(half_life=365, rho=-0.10)
        clubs, played = set(), set()
        for row in past.iter_rows(named=True):
            h, a = row["home"], row["away"]
            model.update(h, a, row["date"].toordinal(), row["hg"], row["ag"])
            if row["season"] == year:
                clubs.update([h, a])
                played.add((h, a))
        seen = set()
        for f in fixtures:
            kickoff = datetime.fromisoformat(f["DateUtc"])
            if not now < kickoff < end or any(
                f[k] is not None for k in ("HomeTeamScore", "AwayTeamScore")
            ):
                continue
            home, away = (ALIASES.get(f[k], f[k]) for k in ("HomeTeam", "AwayTeam"))
            pair = (home, away)
            if pair in played:
                continue
            if home == away or pair in seen or not {home, away} <= clubs:
                raise ValueError(f"Check {league} fixture or aliases: {pair}")
            seen.add(pair)
            p = model.predict(home, away, kickoff.date().toordinal())
            matches.append(
                {
                    "league": league,
                    "home": home,
                    "away": away,
                    "kickoff": kickoff.isoformat(),
                    "probabilities": [round(v, 8) for v in p],
                }
            )
    return {
        "generated": now.isoformat(),
        "through": end.isoformat(),
        "model": "Poisson + Dixon-Coles v1",
        "matches": sorted(matches, key=lambda m: m["kickoff"]),
    }


def save(snapshot, folder):
    folder.mkdir(parents=True, exist_ok=True)
    name = datetime.fromisoformat(snapshot["generated"]).strftime("%Y%m%dT%H%M%S%fZ")
    path = folder / f"{name}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(snapshot, indent=2) + "\n")
    tmp.replace(path)
    return path


def upcoming(now):
    path = max(ARCHIVE.glob("*.json"), default=EXAMPLE)
    snapshot = json.loads(path.read_text())
    snapshot["matches"] = [
        m for m in snapshot["matches"] if datetime.fromisoformat(m["kickoff"]) > now
    ]
    return snapshot


def main():
    now = datetime.now(UTC)
    year = now.year - int(now.month < 7)
    with ThreadPoolExecutor(max_workers=4) as pool:
        feeds = {l: pool.submit(fetch, l, year) for l in FEEDS}
        jobs = [
            pool.submit(season, y, d, y == year)
            for y in range(year - 20, year + 1)
            for d in DIVISIONS
        ]
        results = combine([j.result() for j in jobs])
        schedules = {l: j.result() for l, j in feeds.items()}
    snapshot = predict(results, schedules, datetime.now(UTC))
    print(len(snapshot["matches"]), "forecasts saved to", save(snapshot, ARCHIVE))


if __name__ == "__main__":
    main()

"""Build a browsable GitHub feed from the current predictions and scoreboard."""

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.forecast import ARCHIVE
from app.history import ROOT
from app.main import LEAGUES, predictions, scoreboard

NAIROBI = ZoneInfo("Africa/Nairobi")


def write(folder):
    data, board = predictions(), scoreboard()
    now = datetime.now(NAIROBI)
    results = board["results"]
    hits = sum(row["correct"] for row in results)
    lines = [
        "# Fixturecast",
        f"Checked {now:%d %b %Y at %H:%M EAT}. All kickoffs use Nairobi time.",
        f"{len(results)} scored · {board['pending']} awaiting scores · {board['upcoming']} upcoming",
        "## Upcoming matches",
        "| Kickoff | League | Match | Most likely outcome | Chance |",
        "|---|---|---|---|---:|",
    ]
    for row in data["matches"]:
        start = datetime.fromisoformat(row["kickoff"]).astimezone(NAIROBI)
        home, away = row["home"], row["away"]
        probs = row["probabilities"]
        pick = [home, "Draw", away][probs.index(max(probs))]
        if max(probs) < 0.5:
            pick = f"{pick} (uncertain)"
        lines.append(
            f"| {start:%d %b %H:%M} | {LEAGUES[row['league']]} | {home} vs {away} | {pick} | {max(probs):.1%} |"
        )
    lines.append("## Latest results")
    if results:
        lines.extend(
            [
                f"{hits}/{len(results)} correct ({hits / len(results):.1%}) across all scored fixtures.",
                "| Match | Full time | Original pick | Verdict |",
                "|---|---|---|---|",
            ]
        )
        for row in results[:50]:
            probs = row["probabilities"]
            home, away = row["home"], row["away"]
            pick = [home, "Draw", away][probs.index(max(probs))]
            verdict = "Correct" if row["correct"] else "Incorrect"
            lines.append(f"| {home} vs {away} | {row['score']} | {pick} | {verdict} |")
    else:
        lines.append("Waiting for final scores.")
    lines.append(
        "Sources · [Football-Data](https://www.football-data.co.uk/) and [FixtureDownload](https://fixturedownload.com/)"
    )
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "README.md").write_text(
        "\n\n".join(lines).replace("|\n\n|", "|\n|") + "\n"
    )
    (folder / "latest.json").write_text(
        json.dumps(
            {
                "checked": now.isoformat(),
                "predictions": data,
                "scoreboard": board,
                "leagues": LEAGUES,
            },
            indent=2,
        )
        + "\n"
    )
    shutil.copytree(ARCHIVE, folder / "snapshots", dirs_exist_ok=True)
    if (ROOT / "scores.parquet").exists():
        shutil.copy2(ROOT / "scores.parquet", folder)


if __name__ == "__main__":
    write(Path(sys.argv[1]))

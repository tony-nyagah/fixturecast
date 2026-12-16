# Fixturecast

How likely is a home win, a draw or an away win? Fixturecast is a project for forecasting upcoming European football matches and measuring how well those probabilities hold up after full time.

## Upcoming predictions

**Predictions** shows both clubs and the draw probability. Search by club, filter by Nairobi date, league or confidence, and sort by kickoff or strongest pick. The confidence labels describe the highest of the three probabilities. They are display conventions, not guarantees.

| Highest probability | Label |
| --- | --- |
| Below 50% | Uncertain |
| 50% to under 60% | Slight favourite |
| 60% to under 70% | Favourite |
| 70% or more | Strong favourite |

When no outcome reaches 50% and the two highest probabilities are within five percentage points, the view says “Too close to call”. The scoring rule still evaluates the top outcome for every match. Shirts illustrate club colours.

**Results** reads existing scores and upcoming and pending counts from `GET /api/scoreboard`. An empty archive shows a waiting message. Opening the page never downloads results.

**Performance** separates the first recorded forecasts from the historical evaluation. The live section includes overall and 30-day accuracy, league and probability groups. The historical section also compares seasons and models. To regenerate the bundled aggregates after running the benchmark, run `uv run python -m app.report` from backend and rebuild the frontend.

The [first saved forecast](backend/examples/2026-12-16.json) covers 39 matches on December 18–21, 2026. Kickoffs can change.

### Automatic updates on GitHub

[View the shared forecasts and scores](https://github.com/tony-nyagah/fixturecast/tree/fixturecast-data) or [check the latest run](https://github.com/tony-nyagah/fixturecast/actions/workflows/refresh.yml). GitHub Actions checks results at 03:17, 09:17, 15:17 and 21:17 Nairobi time. Runs may start late. The first successful run each UTC day creates a new seven-day forecast. Only the fixturecast-data branch receives generated files. It preserves the forecast archive independently of your local installation.

To build a portable HTML dashboard, run these commands in frontend after npm ci. The file reads the shared feed on opening and every minute while visible. When offline it starts with the data saved at build time.

```sh
npm run build
curl -fsSL https://raw.githubusercontent.com/tony-nyagah/fixturecast/fixturecast-data/latest.json -o dist/latest.json
node standalone.mjs dist/latest.json dist/Fixturecast-Live.html
```

### Automatic updates on your own server

Running FastAPI on Linux or macOS starts a background scheduler. Install curl, keep the API running and persist backend/data. On first startup it checks results and generates forecasts. Scores refresh every six hours and fixtures daily, measured from the last successful run. Failed jobs retry in 30 minutes. A restart catches up overdue jobs. Workers sharing the same local data folder coordinate with a file lock. The API serves existing data during refreshes.

The dashboard checks the API every minute while visible and when you return to the tab. It keeps the last data if the connection drops. Static HTML snapshots remain frozen. Set FIXTURECAST_AUTO_REFRESH=0 to disable the scheduler for offline work or tests. Windows users can run the commands below manually or in WSL.

### Manual refresh

From the backend directory with uv and curl installed, run

```sh
uv run python -m app.forecast
uv run python -m app.score
```

The first command fetches [FixtureDownload](https://fixturedownload.com/) schedules, refreshes current [Football-Data](https://www.football-data.co.uk/) results and caches 20 preceding seasons. The first download may take several minutes. The model uses the Poisson rates and Dixon-Coles correction described below. It excludes today's scores because the history records dates without exact finish times. A club needs at least one prior appearance in this season's results. Unknown names stop the refresh so that the previous snapshot remains available.

Each successful run saves a timestamped seven-day snapshot in backend/data/snapshots. Keep this directory between runs. GET /api/predictions reads the newest snapshot, falling back to the bundled example, and removes fixtures at kickoff. Probabilities are in home, draw, away order.

### Update results without generating new forecasts

Run this from the backend directory after full-time scores are published, then reload the Results tab.

```sh
uv run python -m app.score --refresh
```

This fetches Football-Data results only for leagues and seasons represented in the archive. A match remains pending after kickoff until its final score is available. The refresh preserves the previous score file if a feed fails or a previously recorded match disappears. Corrections to final scores can update accuracy. Forecast snapshots stay unchanged.

For offline scoring, `uv run python -m app.score` compares the earliest forecast per league, UTC match date and home/away pair with cached full-time results. It writes scores.parquet when results match. A postponed match on a different date needs a fresh prediction. The bundled example is included in scoring.

## Run locally

Use Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 24 and npm. No database or API keys are required. Run each block from the repository root in a separate terminal.

### API

```sh
cd backend
uv sync --locked
uv run uvicorn app.main:app --reload
```

Visit [interactive API docs](http://127.0.0.1:8000/docs). GET /api/health checks availability and GET /api/leagues returns league names keyed by country code.

### Dashboard

```sh
cd frontend
npm ci
npm run dev
```

Open [localhost:5173](http://localhost:5173) or the URL Vite prints. Vite forwards /api requests to FastAPI on port 8000. If forecasts fail to load, start the API and reload the page.

## Checks

From the repository root, after installation, run

```sh
(cd backend && uv run --locked pytest -q)
(cd frontend && npm run build)
```

The build type-checks the vanilla TypeScript client and bundles it with Bulma into frontend/dist. A deployment will need to route /api to FastAPI separately.

## How much history helps?

On 7,230 matches from 2020–21 through 2023–24, default Elo improved from 51.29% accuracy with one prior season to 52.71% with twenty. Ten seasons reached 52.57%. The log loss difference between ten and twenty was under 0.000004. That is weak evidence for needing all twenty years.

### Reproduce the experiment

From the backend directory, fetch [Football-Data](https://www.football-data.co.uk/data.php) CSVs and run the benchmark.

```sh
uv run python -m app.history --since 2000
uv run python -m app.benchmark
```

The importer generates the five league URLs for each season through the current July–June season. It caches CSVs in backend/data/raw. Add `--refresh` to download fresh copies. A failed download stops the rebuild. If the newest season is unavailable, pass explicit season start years through the previous season instead. Each import replaces the local results.parquet with only the requested seasons.

For a quick check of the original two-choice Elo picks, run `uv run python -m app.elo 2026-07-01`. That command carries ratings through all imported years. To reproduce the original three-season run, first use `uv run python -m app.history 2024 2025 2026`. Restore the full history before running the benchmark.

### Data checks

The [December 2026 audit](benchmarks/audit.csv) covers 47,414 matches across 135 league-seasons from 2000–01 through December 14, 2026. The gap counts missing pairings relative to a double round robin among observed clubs. The only gaps were the shortened 2019–20 Ligue 1 season and the five ongoing seasons. Source names identify teams within each league, so a name change can reset a club's history.

### Walk-forward results

For each target season, rebuild each league model using the preceding seasons. Forecast each match before applying its score. Use the lowest pooled validation log loss to select the default Elo window from 1, 3, 5, 10, 15 and 20 years. Reuse that window for all tuned models. Tune their parameters on the same four validation seasons. The [validation table](benchmarks/validation.csv) records every trial.

The [evaluation table](benchmarks/evaluation.csv) covers 4,209 later matches from 2024–25 through the partial 2026–27 season. Lower log loss and lower multiclass Brier scores mean better probabilities. Accuracy counts the highest-probability outcome.

| Model | Accuracy | Log loss | Brier |
| --- | ---: | ---: | ---: |
| Default Elo, two prior seasons | 52.22% | 0.99369 | 0.59237 |
| Tuned Elo | 51.70% | 0.99037 | 0.59033 |
| Poisson | 52.58% | 0.99046 | 0.58986 |
| Poisson with Dixon-Coles correction | 52.60% | 0.98965 | 0.58971 |

- Elo starts at 1500. Defaults are K=20 and a 60-point home bonus. Validation selected K=10, a 40-point bonus and no time decay. A draw heuristic peaks at 26% for evenly matched clubs, so Elo never picks a draw as the likeliest outcome.
- Poisson estimates attack and defence from scoring and conceding rates, with ten matches of shrinkage toward league averages. The selected half-life was 365 days. Expected goals are capped at six per side.
- The Dixon-Coles variant adjusts the four lowest scorelines with rho = -0.10. It uses the same rate estimates as Poisson. The one extra correct prediction is too small a margin to establish superiority.

Local outputs in backend/data include the three CSV reports and forecasts.parquet with per-match probabilities. Actual outcome indices are 0 for home, 1 for draw and 2 for away. The published tables are a snapshot. Refreshing results changes the evaluation sample.

## Next steps

Check calibration by league and outcome, especially draws, as the archive grows.

## Run on Kubernetes

See the [single-node k3s setup for Oracle](deploy/oracle/README.md) for installation, Cloudflare Tunnel, verification and rollback.

# Fixturecast

How likely is a home win, a draw or an away win? Fixturecast is a project for forecasting upcoming European football matches and measuring how well those probabilities hold up after full time.

**Current status** — The API and dashboard run locally. The dashboard loads the Premier League, La Liga, Bundesliga, Serie A and Ligue 1 from the API. The command line importer and model benchmarks work with historical results. Upcoming fixtures and three-way probabilities are still in development.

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

Open [localhost:5173](http://localhost:5173) or the URL Vite prints. Vite forwards /api requests to FastAPI on port 8000. If the league list fails to load, start the API and click **Try again**.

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

1. Map team aliases and import upcoming fixtures with UTC kickoffs.
2. Check calibration by league and outcome, especially draws.
3. Publish timestamped forecasts and preserve them for evaluation after full time.

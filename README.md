# Fixturecast

How likely is a home win, a draw or an away win? Fixturecast is a project for forecasting upcoming European football matches and measuring how well those probabilities hold up after full time.

**Current status** — The API and dashboard run locally. The dashboard loads the Premier League, La Liga, Bundesliga, Serie A and Ligue 1 from the API. The command line importer and Elo backtest work with historical results. Upcoming fixtures and three-way probabilities are still in development.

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

## Replay historical matches

From the backend directory, import three seasons from [Football-Data](https://www.football-data.co.uk/data.php) and evaluate picks from July 2026 onward.

```sh
uv run python -m app.history 2024 2025 2026
uv run python -m app.elo 2026-07-01
```

Each year starts a season. The importer caches CSVs under `backend/data/raw` and rebuilds `backend/data/results.parquet` from the requested seasons only. Repeat the full import with `--refresh` to fetch updated scores. Check the printed counts and latest dates before interpreting results. Local data stays out of Git.

The replay starts each club at 1500 within its league. It uses the source team names, carries ratings across seasons and gives the home team 60 extra points for each comparison. K is 20. These are starting assumptions. Each result updates both ratings only after the pick is recorded.

The report counts correct Elo picks and correct home-only picks. Both methods miss every draw. Divide each count by matches for accuracy. Elo expected score gives half credit for a draw during rating updates and cannot be read as a win probability.

## Next steps

1. Map team aliases and import upcoming fixtures with UTC kickoffs.
2. Estimate home advantage and draw rates using earlier seasons. Evaluate three-way forecasts with log loss and calibration.
3. Publish timestamped forecasts and preserve them for evaluation after full time.

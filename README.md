# Fixturecast

How likely is a home win, a draw or an away win? Fixturecast is a project for forecasting upcoming European football matches and measuring how well those probabilities hold up after full time.

**Current status** — The API and dashboard run locally. The dashboard loads the Premier League, La Liga, Bundesliga, Serie A and Ligue 1 from the API. Live fixtures, ratings and predictions are still to come.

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

## Forecasting roadmap

1. Import historical results and upcoming fixtures with Polars. Normalize team identifiers and kickoff times in UTC.
2. Adapt the [World Cup simulator](https://github.com/tony-nyagah/worldcup-2026-predictor) to update Elo ratings after each result. Estimate draw rates and home advantage from past matches.
3. Replay matches chronologically using only information available before kickoff. Compare Elo against league-wide outcome frequencies using log loss and calibration.
4. Publish timestamped probabilities for all three outcomes. Preserve each forecast and score it against the final result.

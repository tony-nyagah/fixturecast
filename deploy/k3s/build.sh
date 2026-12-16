#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../frontend"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
curl -fsSL --retry 2 --max-time 60 \
  https://raw.githubusercontent.com/tony-nyagah/fixturecast/fixturecast-data/latest.json \
  -o "$work/feed.json"
# Bound the offline fallback size as results accumulate. Online fetches use all results.
node --input-type=module - "$work/feed.json" <<'JS'
import fs from 'node:fs'
const path = process.argv[2]
const feed = JSON.parse(fs.readFileSync(path))
if (!Array.isArray(feed.predictions.matches)) throw Error('Invalid forecasts')
if (feed.scoreboard.results.length > 250) {
  feed.scoreboard.results = []
}
fs.writeFileSync(path, JSON.stringify(feed))
JS
npm ci --no-audit --no-fund
npm run build
node standalone.mjs "$work/feed.json" "$work/index.html"
test "$(wc -c < "$work/index.html")" -lt 1000000
mv "$work/index.html" ../deploy/k3s/index.html

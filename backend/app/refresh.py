"""Run the refresh jobs outside the request path, at most once per interval."""

import asyncio
import json
import logging
import os
import subprocess
import sys
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.history import ROOT

LOG = logging.getLogger("uvicorn.error")
JOBS = {
    "scores": (timedelta(hours=6), ["app.score", "--refresh"]),
    "forecasts": (timedelta(days=1), ["app.forecast"]),
}
RETRY = timedelta(minutes=30)


def run(command):
    subprocess.run(
        [sys.executable, "-m", *command],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        timeout=1800,
    )


def tick(folder=ROOT, runner=run, clock=lambda: datetime.now(UTC)):
    # Share a lock and success timestamps across reloads and worker processes.
    import fcntl

    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "refresh.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        path = folder / "refresh.json"
        state = json.loads(path.read_text()) if path.exists() else {}
        for name, (interval, command) in JOBS.items():
            job = state.setdefault(name, {})
            if job.get("next") and clock() < datetime.fromisoformat(job["next"]):
                continue
            try:
                runner(command)
            except (OSError, subprocess.SubprocessError):
                LOG.exception(
                    "Fixturecast %s refresh failed. Retrying in 30 minutes", name
                )
                job["next"] = (clock() + RETRY).isoformat()
            else:
                job["success"] = clock().isoformat()
                job["next"] = (clock() + interval).isoformat()
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(state, indent=2))
            tmp.replace(path)


async def loop():
    while True:
        try:
            await asyncio.to_thread(tick)
        except Exception:
            LOG.exception("Could not run Fixturecast scheduler")
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(app):
    if os.getenv("FIXTURECAST_AUTO_REFRESH", "0") != "1" or os.name != "posix":
        yield
        return
    task = asyncio.create_task(loop())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

import json
import subprocess
from datetime import UTC, datetime, timedelta

from app.refresh import tick


def test_restart_and_independent_schedules(tmp_path):
    now = datetime(2026, 12, 16, tzinfo=UTC)
    calls = []

    def poll(hours):
        tick(tmp_path, calls.append, lambda: now + timedelta(hours=hours))

    poll(0)
    poll(0)
    poll(5)
    assert calls == [["app.score", "--refresh"], ["app.forecast"]]
    poll(6)
    assert calls[2:] == [["app.score", "--refresh"]]
    poll(24)
    assert calls[3:] == calls[:2]


def test_failed_job_retries_without_blocking_other_job(tmp_path):
    now = datetime.now(UTC)
    calls = []

    def fail_once(command):
        calls.append(command)
        if len(calls) == 1:
            raise subprocess.CalledProcessError(1, command)

    tick(tmp_path, fail_once, lambda: now)
    state = json.loads((tmp_path / "refresh.json").read_text())
    assert "success" not in state["scores"]
    assert "success" in state["forecasts"]
    tick(tmp_path, fail_once, lambda: now + timedelta(minutes=29))
    assert len(calls) == 2
    tick(tmp_path, fail_once, lambda: now + timedelta(minutes=30))
    assert calls[2:] == [["app.score", "--refresh"]]


def test_second_worker_skips_active_run(tmp_path):
    calls = []
    tick(tmp_path, lambda command: tick(tmp_path, calls.append))
    assert not calls

"""The hosted job loop: which scheduled jobs are due, catch-up without double runs, and background jobs that
keep scores ticking (real subprocesses, stand-in commands, in-memory job_runs)."""

import sys
from datetime import datetime, timedelta, timezone

from polypicker import loop

UTC = timezone.utc


def at(h, m=0, day=28):
    return datetime(2026, 12, day, h, m, tzinfo=UTC)


def test_run_all_slots():
    assert loop.last_slot("run-all", at(11, 0)) == at(11)
    assert loop.last_slot("run-all", at(17, 59)) == at(11)
    assert loop.last_slot("run-all", at(18, 5)) == at(18)
    assert loop.last_slot("run-all", at(3, 0)) == at(18, day=27)   # after midnight: yesterday evening's


def test_run_all_due_once_per_slot_and_catches_up():
    assert loop.is_due("run-all", at(11, 1), None)                 # never ran
    assert loop.is_due("run-all", at(14, 0), at(18, day=27))       # the 11:00 one was missed: run it late, once
    assert not loop.is_due("run-all", at(14, 3), at(14, 0))        # ... and not again
    assert not loop.is_due("run-all", at(17, 59), at(11, 2))
    assert loop.is_due("run-all", at(18, 0), at(11, 2))


def test_refresh_window():
    assert loop.last_slot("refresh", at(22, 10)) == at(22)
    assert loop.last_slot("refresh", at(1, 45)) == at(1, 30)
    assert loop.last_slot("refresh", at(15, 0)) is None             # outside 22:00-03:30 UTC
    assert loop.is_due("refresh", at(22, 31), at(22, 0))
    assert not loop.is_due("refresh", at(22, 40), at(22, 31))
    assert not loop.is_due("refresh", at(4, 10), at(1, 0))         # window over: no stale catch-up


def test_loop_runs_scores_every_tick_and_jobs_in_background(monkeypatch, tmp_path):
    runs: dict[str, dict] = {"run-all": {"started_at": at(11, 5)}}   # this morning's run-all already done
    monkeypatch.setattr(loop, "ensure_table", lambda e: None)
    monkeypatch.setattr(loop, "last_started", lambda e, job: runs.get(job, {}).get("started_at"))

    def mark(e, job, *, started=None, ok=None):
        if started is not None:
            runs[job] = {"started_at": started, "ok": None}
        else:
            runs[job]["ok"] = ok
    monkeypatch.setattr(loop, "mark", mark)
    calls = []
    scripts = {"scores": "print('scores')", "run-all": "import time; time.sleep(1.2)", "refresh": "raise SystemExit(3)"}

    def cmd(job):
        calls.append(job)
        return [sys.executable, "-c", scripts[job]]
    monkeypatch.setattr(loop, "_cmd", cmd)
    monkeypatch.setattr(loop, "MIN_LEFT", {"run-all": 0, "refresh": 0})
    clock = iter([at(18, 1), at(18, 2), at(22, 1), at(22, 2)] + [at(22, 3)] * 50)
    stats = loop.run_loop(None, minutes=0.03, tick=0, logdir=str(tmp_path), clock=lambda: next(clock),
                          sleep=lambda s: __import__("time").sleep(0.3))
    assert calls[0] == "run-all" and calls.count("run-all") == 1          # due at 18:00, started once
    assert calls.index("refresh") > calls.index("run-all") + 1          # never alongside run-all
    assert calls.count("scores") >= 3                                     # kept ticking while run-all ran
    assert runs["run-all"]["ok"] is True and runs["run-all"]["started_at"] == at(18, 1)
    assert stats["started"][0] == "run-all@18:01"
    assert runs["refresh"]["ok"] is False and "refresh" in stats["failed"]   # a failed job is recorded as failed


def test_cli_registers_loop():
    from typer.testing import CliRunner

    from polypicker.cli import app
    out = CliRunner().invoke(app, ["loop", "--help"])
    assert out.exit_code == 0 and "run-all" in out.output
    assert timedelta(minutes=loop.TIMEOUT_MIN["run-all"]) > timedelta(minutes=30)


def test_scores_grades_games_the_moment_they_end(monkeypatch):
    """A game that was in progress before the sync and is final after it gets its sport's forecasts graded."""
    from polypicker import cli
    snapshots = iter([{("nba", 1), ("nba", 2), ("soccer:ENG.1", 9)},   # before the sync
                      {("nba", 1), ("nba", 2), ("soccer:ENG.1", 9)},   # (in-progress counts)
                      {("nba", 2), ("soccer:ENG.1", 9)}])              # after: NBA game 1 went final
    monkeypatch.setattr(cli, "_in_progress_ids", lambda: next(snapshots))
    monkeypatch.setattr(cli, "_soccer_in_progress", lambda: ["epl"])
    monkeypatch.setattr(cli, "_job_start", lambda job: "run")
    monkeypatch.setattr(cli, "_job_end", lambda *a, **k: None)
    monkeypatch.setattr(cli, "_dump", lambda x: None)
    ran = []
    monkeypatch.setattr(cli, "_step", lambda name, fn, *a, **k: ran.append(name) or True)
    cli.scores()
    assert ran == ["nba sync", "soccer sync epl", "nba grade", "value grade", "combos"]   # soccer still live: no grade

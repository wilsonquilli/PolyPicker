"""The always-on job loop (hosted on GitHub Actions; replaces GitHub's cron schedule, which drops most runs and
starts the rest hours late).

One process runs for a few hours:

* every ``tick`` seconds: ``polypicker scores`` (live scores, finals, grading of games that just ended, combos)
  and a ping of the API so Render's free instance never falls asleep;
* ``run-all`` at 11:00 and 18:00 UTC and ``refresh`` every 30 minutes 22:00-03:30 UTC, in the background so scores
  keep ticking while they run. Each is killed if it overruns.

What already ran is kept in the ``job_runs`` table, so a loop that starts late (or the next loop, after a handoff)
catches up on a missed run-all exactly once and never runs one twice. The workflow starts the next loop when this
one ends, and a watchdog workflow restarts the chain if it ever breaks.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.engine import Engine

log = logging.getLogger("polypicker.loop")

RUN_ALL_HOURS = (11, 18)                  # UTC
REFRESH_HOURS = (22, 23, 0, 1, 2, 3)      # UTC, on the hour and half hour
TIMEOUT_MIN = {"run-all": 40, "refresh": 20, "scores": 8}
MIN_LEFT = {"run-all": 35, "refresh": 15}  # don't start a job the loop can't wait for


def last_slot(job: str, now: datetime) -> datetime | None:
    """The most recent scheduled time of ``job`` at or before ``now`` (UTC). None if a refresh isn't in its window."""
    now = now.astimezone(timezone.utc)
    if job == "run-all":
        for back in range(0, 3):
            day = (now - timedelta(days=back)).replace(minute=0, second=0, microsecond=0)
            slots = [day.replace(hour=h) for h in sorted(RUN_ALL_HOURS, reverse=True)]
            for s in slots:
                if s <= now:
                    return s
        return None
    if job == "refresh":
        s = now.replace(minute=0 if now.minute < 30 else 30, second=0, microsecond=0)
        return s if s.hour in REFRESH_HOURS else None
    raise ValueError(job)


def ensure_table(engine: Engine) -> None:
    with engine.begin() as c:
        c.execute(text("""CREATE TABLE IF NOT EXISTS job_runs (
            job text PRIMARY KEY, started_at timestamptz, finished_at timestamptz, ok boolean)"""))


def last_started(engine: Engine, job: str) -> datetime | None:
    with engine.connect() as c:
        return c.execute(text("SELECT started_at FROM job_runs WHERE job = :j"), {"j": job}).scalar()


def mark(engine: Engine, job: str, *, started: datetime | None = None, ok: bool | None = None) -> None:
    with engine.begin() as c:
        if started is not None:
            c.execute(text("""INSERT INTO job_runs (job, started_at, finished_at, ok) VALUES (:j, :s, NULL, NULL)
                              ON CONFLICT (job) DO UPDATE SET started_at = :s, finished_at = NULL, ok = NULL"""),
                      {"j": job, "s": started})
        else:
            c.execute(text("UPDATE job_runs SET finished_at = now(), ok = :ok WHERE job = :j"), {"j": job, "ok": ok})


def is_due(job: str, now: datetime, last: datetime | None) -> bool:
    slot = last_slot(job, now)
    if slot is None:
        return False
    if job == "refresh" and now - slot > timedelta(minutes=30):
        return False
    return last is None or last < slot


@dataclass
class Child:
    job: str
    proc: subprocess.Popen
    started: float
    logfile: str
    timeout_s: float = field(default=0)


def _cmd(job: str) -> list[str]:
    exe = os.path.join(os.path.dirname(sys.executable), "polypicker")
    return [exe if os.path.exists(exe) else "polypicker", job]


def _tail(path: str, n: int = 25) -> str:
    try:
        with open(path, errors="replace") as f:
            return "".join(f.readlines()[-n:])
    except OSError:
        return ""


def _ping(url: str | None) -> None:
    if not url:
        return
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/api/v1/health", timeout=90) as r:
            r.read()
    except Exception as e:  # noqa: BLE001
        log.warning("API ping failed: %s", e)


def run_loop(engine: Engine, minutes: float, tick: int = 180, api_url: str | None = None,
             logdir: str = "/tmp", clock=lambda: datetime.now(timezone.utc), sleep=time.sleep) -> dict:
    """Run until ``minutes`` have passed and every background job has ended (each is bounded by its timeout);
    scores keep ticking while the last ones finish."""
    ensure_table(engine)
    t_end = time.monotonic() + minutes * 60
    children: dict[str, Child] = {}
    stats = {"ticks": 0, "scores_failed": 0, "started": [], "failed": []}

    def reap() -> None:
        for job, ch in list(children.items()):
            rc = ch.proc.poll()
            overdue = time.monotonic() - ch.started > ch.timeout_s
            if rc is None and overdue:
                log.error("%s ran past %d min: killed", job, TIMEOUT_MIN[job])
                ch.proc.kill()
                rc = ch.proc.wait()
            if rc is None:
                continue
            ok = rc == 0
            mark(engine, job, ok=ok)
            log.info("%s finished in %.1f min (%s)", job, (time.monotonic() - ch.started) / 60, "ok" if ok else f"exit {rc}")
            if not ok:
                stats["failed"].append(job)
                print(f"--- last lines of {job} ---\n{_tail(ch.logfile)}", flush=True)
            del children[job]

    while time.monotonic() < t_end or children:
        stats["ticks"] += 1
        reap()
        left_min = (t_end - time.monotonic()) / 60
        now = clock()
        for job in ("run-all", "refresh"):
            if job in children or left_min < MIN_LEFT[job]:   # also: none once the loop's time is up
                continue
            if job == "refresh" and "run-all" in children:   # run-all does everything refresh does
                continue
            if is_due(job, now, last_started(engine, job)):
                logfile = os.path.join(logdir, f"{job}.log")
                mark(engine, job, started=now)
                f = open(logfile, "w")  # noqa: SIM115 (kept open for the child's lifetime)
                proc = subprocess.Popen(_cmd(job), stdout=f, stderr=subprocess.STDOUT)
                children[job] = Child(job, proc, time.monotonic(), logfile, TIMEOUT_MIN[job] * 60)
                stats["started"].append(f"{job}@{now:%H:%M}")
                log.info("started %s (slot %s)", job, f"{last_slot(job, now):%H:%M} UTC")

        t0 = time.monotonic()
        scores_log = os.path.join(logdir, "scores.log")
        try:
            with open(scores_log, "w") as f:
                rc = subprocess.run(_cmd("scores"), stdout=f, stderr=subprocess.STDOUT,
                                    timeout=TIMEOUT_MIN["scores"] * 60).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
        if rc != 0:
            stats["scores_failed"] += 1
            print(f"scores failed ({rc}):\n{_tail(scores_log, 15)}", flush=True)
        _ping(api_url)
        log.info("tick %d: scores %s in %.0fs; running: %s", stats["ticks"], "ok" if rc == 0 else "FAILED",
                 time.monotonic() - t0, ", ".join(children) or "-")
        reap()
        if time.monotonic() >= t_end and not children:
            break
        sleep(max(5.0, tick - (time.monotonic() - t0)))
    return stats

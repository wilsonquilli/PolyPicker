"""Ship locally retrained models to the hosted database without re-uploading everything.

Training runs on the Mac (weekly); the hosted jobs only forecast, grade and sync, so they never create models. That
makes the local ``models`` table the source of truth: every model the hosted database lacks is copied over with the
same id (forecast rows reference models by id), and the hosted ``is_active`` flags are set to match. Nothing else in
the hosted database is touched, so its newer forecasts, results and grades stay intact.

Guards: an id present on both sides must be the same model (same target and version), otherwise the two databases
have diverged and nothing is written. Everything happens in one transaction.
"""

from __future__ import annotations

from sqlalchemy import Engine, create_engine, text

COLS = ("id", "target", "version", "algorithm", "train_start", "train_end", "validation_start", "validation_end",
        "params", "metrics", "artifact_path", "artifact_blob", "is_active", "trained_at")


def remote_engine(url: str) -> Engine:
    """Supabase gives ``postgresql://`` URLs; SQLAlchemy needs the psycopg driver named."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return create_engine(url, pool_pre_ping=True)


def push_models(local: Engine, remote: Engine, dry_run: bool = False) -> dict:
    with local.connect() as lc:
        loc = {r.id: r for r in lc.execute(text("SELECT id, target, version, is_active FROM models"))}
    with remote.connect() as rc:
        rem = {r.id: r for r in rc.execute(text("SELECT id, target, version, is_active FROM models"))}

    diverged = [i for i in loc.keys() & rem.keys() if (loc[i].target, loc[i].version) != (rem[i].target, rem[i].version)]
    if diverged:
        raise RuntimeError(f"Local and hosted models differ for ids {sorted(diverged)[:10]}: the databases have diverged. "
                           "Nothing was written; re-upload with scripts/deploy/push_to_supabase.sh instead.")
    missing = sorted(loc.keys() - rem.keys())
    flips = sorted(i for i in loc.keys() & rem.keys() if loc[i].is_active != rem[i].is_active)
    remote_only = sorted(rem.keys() - loc.keys())
    plan = {"copy": [f"{loc[i].target} {loc[i].version} (id {i})" for i in missing],
            "activate": [f"{loc[i].target} {loc[i].version}" for i in flips if loc[i].is_active],
            "deactivate": [f"{loc[i].target} {loc[i].version}" for i in flips if not loc[i].is_active],
            "hosted_only_ids_left_alone": remote_only, "dry_run": dry_run}
    if dry_run or not (missing or flips):
        return plan

    with local.connect() as lc:
        rows = [dict(r._mapping) for r in lc.execute(
            text(f"SELECT {', '.join(COLS)} FROM models WHERE id = ANY(:ids)"), {"ids": missing})] if missing else []
    with remote.begin() as rc:
        if rows:
            vals = ", ".join(f"CAST(:{c} AS jsonb)" if c in ("params", "metrics") else f":{c}" for c in COLS)
            rc.execute(text(f"INSERT INTO models ({', '.join(COLS)}) VALUES ({vals})"), [_jsonable(r) for r in rows])
            # Keep the hosted id sequence ahead of the copied ids.
            rc.execute(text("SELECT setval(pg_get_serial_sequence('models', 'id'), (SELECT max(id) FROM models))"))
        # Match every shared model's active flag to the local one (activate after copying, so a target is never left
        # without an active model mid-transaction from the reader's point of view: the transaction is atomic anyway).
        for i in flips:
            rc.execute(text("UPDATE models SET is_active = :a WHERE id = :i"), {"a": loc[i].is_active, "i": i})
        for r in rows:
            if r["is_active"]:
                rc.execute(text("UPDATE models SET is_active = false WHERE target = :t AND id <> :i AND is_active"),
                           {"t": r["target"], "i": r["id"]})
    return plan


def _jsonable(row: dict) -> dict:
    import json
    out = dict(row)
    for k in ("params", "metrics"):
        if out[k] is not None and not isinstance(out[k], str):
            out[k] = json.dumps(out[k])
    return out

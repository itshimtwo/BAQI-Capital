import datetime as dt
import json
import os
import sqlite3
import time
from pathlib import Path
from zoneinfo import ZoneInfo

from engine import DEFAULT, initial, step

ROOT = Path(os.getenv("BAQI_DATA", "data"))
UK = ZoneInfo("Europe/London")


def connect():
    ROOT.mkdir(exist_ok=True)
    db = sqlite3.connect(ROOT / "lab.db", timeout=15)
    db.row_factory = sqlite3.Row
    return db


def init():
    with connect() as db:
        if db.execute("pragma user_version").fetchone()[0] > 1:
            raise RuntimeError("Unknown schema")
        db.executescript("""
        pragma journal_mode=WAL;
        create table if not exists runs(id integer primary key, state text, source text, updated real);
        create table if not exists events(id integer primary key,run integer,stamp real,kind text,payload text);
        create index if not exists lookup on events(run,kind,id);
        create trigger if not exists immutable before update on events begin select raise(abort,'immutable'); end;
        create trigger if not exists retain before delete on events begin select raise(abort,'immutable'); end;
        create table if not exists health(id integer primary key,beat real,backup text);
        insert or ignore into health values(1,0,null);
        pragma user_version=1;
        """)
        db.execute("begin immediate")
        if not db.execute("select 1 from runs").fetchone():
            run, s = create(db, DEFAULT)
            for _ in range(180):
                advance(db, run, s)
                if s["locked"]:
                    break
            save(db, run, s)


def log(db, run, kind, data):
    db.execute(
        "insert into events(run,stamp,kind,payload) values(?,?,?,?)",
        (run, time.time(), kind, json.dumps(data, allow_nan=False)),
    )


def create(db, c, source="Synthetic · generator v1"):
    s = initial(c)
    run = db.execute(
        "insert into runs(state,source,updated) values(?,?,?)",
        (json.dumps(s), source, time.time()),
    ).lastrowid
    log(
        db,
        run,
        "Created",
        {"config": c, "source": source, "model": "discounted experts v1"},
    )
    return run, s


def latest(db):
    row = db.execute("select * from runs order by id desc limit 1").fetchone()
    return row["id"], json.loads(row["state"])


def save(db, run, s):
    db.execute(
        "update runs set state=?,updated=? where id=?",
        (json.dumps(s, allow_nan=False), time.time(), run),
    )


def advance(db, run, s, price=None, stamp=None):
    event = step(s, price)
    event["observed"] = stamp
    log(db, run, "Bar", event)


def rows(db, run, kind):
    return [
        dict(json.loads(r[0]), stamp=r[1])
        for r in db.execute(
            "select payload,stamp from events where run=? and kind=? order by id",
            (run, kind),
        )
    ]


def report(db, run, s, bars=None):
    if bars is None:
        bars = rows(db, run, "Bar")
    trades = [b["trade"] for b in bars if b["trade"]]
    closed = [t["pnl"] for t in trades if t["pnl"] is not None]
    capital = s["config"]["capital"]
    errors = rows(db, run, "Error")
    return {
        "scope": "Run to date · simulated",
        "balance": s["equity"],
        "pnl": s["equity"] - capital,
        "returnPct": 100 * (s["equity"] / capital - 1),
        "maxDrawdownPct": 100 * s["drawdown"],
        "maxExposurePct": 100 * max((b["exposure"] for b in bars), default=0),
        "wins": sum(x > 0 for x in closed),
        "losses": sum(x < 0 for x in closed),
        "fees": sum(t["fee"] for t in trades),
        "strategyPnL": {
            n: sum(t["pnl"] or 0 for t in trades if t["strategy"] == n)
            for n in s["scores"]
        },
        "riskLock": s["locked"],
        "errors": errors,
        "workerLagSeconds": time.time()
        - db.execute("select beat from health").fetchone()[0],
        "recommendation": "Investigate risk halt before a new run"
        if s["locked"]
        else "Review losing exits and turnover costs"
        if any(x < 0 for x in closed)
        else "Collect more independent samples",
    }


def cycle(now=None):
    now = now or dt.datetime.now(UK)
    day = now.date().isoformat()
    with connect() as db:
        db.execute("begin immediate")
        run, s = latest(db)
        db.execute("update health set beat=?", (time.time(),))
        if s["status"] == "Running":
            advance(db, run, s)
            save(db, run, s)
        if now.hour >= 18 and s.get("reported") != day:
            log(db, run, "Report", dict(date=day, **report(db, run, s)))
            s["reported"] = day
            save(db, run, s)
    if db.execute("select backup from health").fetchone()[0] != day:
        with sqlite3.connect(ROOT / f"{day}.backup") as target:
            db.backup(target)
        with db:
            db.execute("update health set backup=?", (day,))


if __name__ == "__main__":
    init()
    while True:
        try:
            cycle()
        except Exception as exc:
            issue = {"error": type(exc).__name__, "time": time.time()}
            print(json.dumps(issue), flush=True)
            with connect() as db:
                db.execute("begin immediate")
                run, s = latest(db)
                s["status"] = "Paused"
                log(db, run, "Error", issue)
                save(db, run, s)
            raise
        time.sleep(5)

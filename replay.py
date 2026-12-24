"""Offline chronological CSV replay. No future rows passed to engine."""

import csv
import datetime as dt
import hashlib
import io
import math
import sys
from pathlib import Path

import store
from engine import DEFAULT


def replay(path, source, capital=100):
    raw = Path(path).read_bytes()
    store.init()
    with store.connect() as db:
        db.execute("begin immediate")
        if store.latest(db)[1]["status"] == "Running":
            raise ValueError("Pause first")
        run, s = store.create(
            db,
            dict(DEFAULT, market="Historical", capital=capital),
            f"User supplied · {source} · SHA256 {hashlib.sha256(raw).hexdigest()}",
        )
        last = None
        for row in csv.DictReader(io.StringIO(raw.decode())):
            stamp = dt.datetime.fromisoformat(row["time"])
            p = float(row["close"])
            if (
                not stamp.tzinfo
                or (last and stamp <= last)
                or not 0 < p <= 1e9
                or not math.isfinite(p)
            ):
                raise ValueError("Invalid bar")
            store.advance(db, run, s, p, row["time"])
            last = stamp
            if s["locked"]:
                break
        if not last:
            raise ValueError("No data")
        s["status"] = "Complete"
        store.save(db, run, s)
        store.log(db, run, "Report", store.report(db, run, s))


if __name__ == "__main__":
    replay(sys.argv[1], sys.argv[2])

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


def observations(raw):
    """Validate the whole input without exposing future rows to the engine."""
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
    fields = reader.fieldnames
    if not fields or len(fields) != len(set(fields)) or not {"time", "close"} <= set(fields):
        raise ValueError("CSV requires unique time and close columns")
    last = None
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError("Invalid CSV row width")
        try:
            stamp = dt.datetime.fromisoformat(row["time"])
            price = float(row["close"])
        except (ValueError, TypeError) as exc:
            raise ValueError("Invalid bar") from exc
        if (
            stamp.utcoffset() is None
            or (last is not None and stamp <= last)
            or not math.isfinite(price)
            or not 0 < price <= 1e9
        ):
            raise ValueError("Invalid bar")
        last = stamp
        yield price, row["time"]
    if last is None:
        raise ValueError("No data")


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
        for price, stamp in observations(raw):
            if not s["locked"]:
                store.advance(db, run, s, price, stamp)
        s["status"] = "Stopped" if s["locked"] else "Complete"
        store.save(db, run, s)
        store.log(db, run, "Report", store.report(db, run, s))


if __name__ == "__main__":
    replay(sys.argv[1], sys.argv[2])

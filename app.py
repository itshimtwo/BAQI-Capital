import datetime as dt
import json
import os
import secrets
import time

import psutil
from flask import Flask, Response, abort, render_template, request

import store
from engine import MARKETS

app = Flask(__name__)
key = os.environ["BAQI_KEY"]
if len(key) < 24:
    raise RuntimeError("Use a random key of 24+ characters")
store.init()


@app.before_request
def auth():
    a = request.authorization
    if (
        not a
        or a.type != "basic"
        or a.username != "admin"
        or not secrets.compare_digest((a.password or "").encode(), key.encode())
    ):
        return Response(
            "Private simulation lab",
            401,
            {"WWW-Authenticate": 'Basic realm="BAQI Capital"'},
        )
    if request.method == "POST" and request.headers.get("X-Lab") != "simulation":
        abort(403)


@app.after_request
def headers(r):
    r.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'",
        }
    )
    return r


@app.post("/control")
def control():
    with store.connect() as db:
        db.execute("begin immediate")
        run, s = store.latest(db)
        data = request.get_json()
        if not isinstance(data, dict):
            abort(400)
        action = data.get("action")
        if data.get("run") != run:
            abort(409)
        if action == "New" and s["status"] != "Running":
            c = data.get("config")
            if not isinstance(c, dict) or not isinstance(c.get("market"), str):
                abort(400)
            limits = {
                "capital": (10, 500),
                "seed": (0, 999999),
                "exposure": (1, 25),
                "drawdown": (1, 8),
                "loss": (1, 5),
            }
            if (
                set(c) != set(limits) | {"market"}
                or c["market"] not in MARKETS
                or any(
                    type(c[k]) != int or not lo <= c[k] <= hi
                    for k, (lo, hi) in limits.items()
                )
            ):
                abort(400)
            store.create(db, c)
        elif (s["status"], action) in [
            ("Paused", "Start"),
            ("Running", "Pause"),
            ("Running", "Stop"),
            ("Paused", "Stop"),
        ]:
            if (
                action == "Start"
                and time.time() - db.execute("select beat from health").fetchone()[0]
                > 20
            ):
                abort(503)
            s["status"] = {"Start": "Running", "Pause": "Paused", "Stop": "Stopped"}[
                action
            ]
            store.log(db, run, action, {"tick": s["tick"]})
            store.save(db, run, s)
        else:
            abort(409)
    return "", 204


@app.get("/audit/<int:run>")
def audit(run):
    with store.connect() as db:
        return Response(
            "\n".join(
                json.dumps(dict(r))
                for r in db.execute(
                    "select * from events where run=? order by id", (run,)
                )
            ),
            mimetype="application/x-ndjson",
            headers={"Content-Disposition": "attachment; filename=simulation.ndjson"},
        )


@app.get("/")
def dashboard():
    with store.connect() as db:
        db.execute("begin")
        runs = db.execute(
            "select id,source,updated from runs order by id desc"
        ).fetchall()
        run = request.args.get("run", runs[0]["id"], type=int)
        row = db.execute("select * from runs where id=?", (run,)).fetchone()
        if not row:
            abort(404)
        s = json.loads(row["state"])
        bars = store.rows(db, run, "Bar")
        trades = [b for b in reversed(bars) if b["trade"]]
        health = db.execute("select * from health").fetchone()
        return render_template(
            "index.html",
            s=s,
            c=s["config"],
            run=run,
            runs=runs,
            source=row["source"],
            bars=bars,
            trades=trades,
            reports=store.rows(db, run, "Report"),
            errors=store.rows(db, run, "Error"),
            summary=store.report(db, run, s, bars),
            markets=MARKETS,
            online=time.time() - health["beat"] < 20,
            backup=health["backup"],
            cpu=psutil.cpu_percent(0.05),
            memory=psutil.virtual_memory().percent,
            uptime=int(time.time() - psutil.boot_time()),
            updated=dt.datetime.fromtimestamp(row["updated"], store.UK).isoformat(
                timespec="seconds"
            ),
            dbstat=db.execute("pragma quick_check").fetchone()[0],
        )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, threaded=True)

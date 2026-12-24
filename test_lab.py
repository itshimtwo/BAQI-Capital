import datetime as dt
import os
import sqlite3

import pytest

import engine
import replay
import store
from risk import execute


@pytest.fixture
def lab(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    monkeypatch.setenv("BAQI_KEY", "x" * 32)
    store.init()
    import app

    return app.app.test_client()


@pytest.mark.parametrize("capital", [10, 50, 100, 250, 500])
@pytest.mark.parametrize("market", engine.MARKETS)
def test_paths(capital, market):
    cfg = dict(engine.DEFAULT, capital=capital, market=market)
    a, b = engine.initial(cfg), engine.initial(cfg)
    for _ in range(400):
        event = engine.step(a)
        assert event == engine.step(b)
        assert a["cash"] >= 0 and a["units"] >= 0
        assert event["exposure"] <= 0.25
        if a["locked"]:
            assert a["units"] == 0
            break


def test_risk():
    s = engine.initial(engine.DEFAULT)
    s["pending"] = "Buy"
    t = execute(s, 10, 0.001)
    assert t["fee"] > 0 and t["fill"] > 10
    assert execute(s, 5, 0.001)["pnl"] < 0
    assert s["locked"] and execute(s, 10, 0.001) is None


def test_http(lab):
    auth = ("admin", os.environ["BAQI_KEY"])
    assert lab.get("/").status_code == 401
    assert lab.get("/", auth=auth).status_code == 200
    assert lab.post("/control", auth=auth).status_code == 403

    def send(action, c=None):
        return lab.post(
            "/control",
            json={"action": action, "run": 1, "config": c},
            auth=auth,
            headers={"X-Lab": "simulation"},
        ).status_code

    assert send("Start") == 503
    store.cycle()
    assert send("New", dict(engine.DEFAULT, exposure=90)) == 400
    assert send("Start") == 204
    store.cycle()
    assert store.latest(store.connect())[1]["tick"] == 181
    assert send("Pause") == 204
    assert send("Stop") == 204
    assert send("Start") == 409
    assert send("New", engine.DEFAULT) == 204
    assert send("Start") == 409


def test_reports(lab):
    for _ in range(2):
        store.cycle(dt.datetime(2026, 7, 2, 18, tzinfo=store.UK))
    db = store.connect()
    assert len(store.rows(db, 1, "Report")) == 1
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("delete from events")
    assert (store.ROOT / "2026-07-02.backup").exists()


def test_history(lab, tmp_path):
    p = tmp_path / "history.csv"
    p.write_text("time,close\n2025-03-01T00:00Z,12\n2025-03-02T00:00Z,14\n")
    replay.replay(p, "test")
    assert [b["price"] for b in store.rows(store.connect(), 2, "Bar")] == [12, 14]
    p.write_text(p.read_text() + "2024-01-01T00:00Z,10\n")
    with pytest.raises(ValueError):
        replay.replay(p, "test")
    assert store.latest(store.connect())[0] == 2


def test_entry_cannot_cross_loss_floor():
    s = engine.initial(engine.DEFAULT)
    s.update(cash=95.01, pending="Buy")
    assert execute(s, 10, 0.006) is None


def test_next_observation_fill():
    s = engine.initial(engine.DEFAULT)
    for i in range(12):
        assert engine.step(s, 10 + i * 0.1)["trade"] is None
    assert engine.step(s, 12)["trade"]["fill"] == pytest.approx(12 * 1.0008)


def test_backup_recovery(lab):
    now = dt.datetime(2026, 7, 2, 18, tzinfo=store.UK)
    store.cycle(now)
    backup = sqlite3.connect(store.ROOT / "2026-07-02.backup")
    backup.row_factory = sqlite3.Row
    assert store.latest(backup) == store.latest(store.connect())


@pytest.mark.parametrize("csv_text", [
    "", "time,close\n", "time,price\n2025-01-01T00:00Z,10\n",
    "time,close,close\n2025-01-01T00:00Z,10,11\n",
    "time,close\n2025-01-01T00:00Z\n",
    "time,close\n2025-01-01T00:00Z,10,extra\n",
    *[f"time,close\n2025-01-01T00:00Z,{price}\n"
      for price in ["nan", "inf", "0", "-1", "1000000001", "oops"]],
    "time,close\n2025-01-01T00:00,10\n",
    "time,close\n2025-01-01T00:00Z,10\n2025-01-01T01:00+01:00,11\n",
])
def test_malformed_replay_preserves_database(lab, tmp_path, csv_text):
    with store.connect() as db:
        before = list(db.iterdump())
    path = tmp_path / "invalid.csv"
    path.write_text(csv_text, encoding="utf-8")
    with pytest.raises(ValueError):
        replay.replay(path, "malformed input test")
    with store.connect() as db:
        assert list(db.iterdump()) == before


@pytest.mark.parametrize("invalid_tail", [False, True])
def test_replay_validates_after_risk_stop(lab, tmp_path, invalid_tail):
    prices = [10 + i * 0.1 for i in range(13)] + [1, 2]
    text = "time,close\n" + "".join(
        f"2025-01-{i + 1:02d}T00:00Z,{price}\n"
        for i, price in enumerate(prices)
    )
    path = tmp_path / "halt.csv"
    path.write_text(text + ("invalid,price\n" if invalid_tail else ""))
    with store.connect() as db:
        before = list(db.iterdump())
    if invalid_tail:
        with pytest.raises(ValueError):
            replay.replay(path, "risk halt test")
        with store.connect() as db:
            assert list(db.iterdump()) == before
    else:
        replay.replay(path, "risk halt test")
        with store.connect() as db:
            run, state = store.latest(db)
            assert state["locked"] and state["status"] == "Stopped"
            assert state["tick"] == 14 and state["units"] == 0
            assert len(store.rows(db, run, "Bar")) == 14
            assert store.rows(db, run, "Report")[0]["riskLock"]


def test_replay_utf8_bom_and_provenance(lab, tmp_path):
    import hashlib

    path = tmp_path / "bom.csv"
    path.write_text("time,close\n2025-01-01T00:00Z,10\n", encoding="utf-8-sig")
    replay.replay(path, "synthetic fixture")
    with store.connect() as db:
        run, state = store.latest(db)
        assert state["status"] == "Complete" and state["tick"] == 1
        source = store.rows(db, run, "Created")[0]["source"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() in source

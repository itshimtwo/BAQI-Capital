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

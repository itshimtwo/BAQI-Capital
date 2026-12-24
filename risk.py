"""Long-only virtual ledger. Values in GBP, quantities in thousandths."""

from math import floor


def execute(s, price, spread):
    c = s["config"]
    equity = s["cash"] + s["units"] * price
    s["peak"] = max(s["peak"], equity)
    dd = 1 - equity / s["peak"]
    s["drawdown"] = max(s["drawdown"], dd)
    if dd >= c["drawdown"] / 100 or equity <= c["capital"] * (1 - c["loss"] / 100):
        s["locked"] = True
    floor_value = max(
        s["peak"] * (1 - c["drawdown"] / 100), c["capital"] * (1 - c["loss"] / 100)
    )
    cap = equity * c["exposure"] / 100
    order = s["pending"]
    if s["locked"] or s["units"] * price > cap:
        order = "Exit"
    if order == "Exit" and s["units"]:
        fill = price * (1 - spread)
        gross = s["units"] * fill
        fee = gross * 0.001
        pnl = gross - fee - s["basis"]
        trade = {
            "side": "Sell",
            "cause": "Risk lock"
            if s["locked"]
            else "Exposure limit"
            if s["units"] * price > cap
            else "Signal",
            "units": s["units"],
            "entry": s["entry"],
            "fill": fill,
            "fee": fee,
            "pnl": pnl,
            "strategy": s["owner"],
        }
        s["cash"] += gross - fee
        if s["cash"] <= floor_value:
            s["locked"] = True
        s.update(units=0, basis=0, entry=0)
        return trade
    if order == "Buy" and not s["units"] and not s["locked"]:
        fill = price * (1 + spread)
        qty = floor(min(cap * 0.9, s["cash"]) / (fill * 1.001) * 1000) / 1000
        gross = qty * fill
        fee = gross * 0.001
        if gross < 1 or gross + fee > s["cash"]:
            return
        if equity - gross - fee + qty * price <= floor_value:
            return
        s.update(
            units=qty,
            cash=s["cash"] - gross - fee,
            basis=gross + fee,
            entry=fill,
            owner=s["leader"],
        )
        return {
            "side": "Buy",
            "cause": "Signal",
            "units": qty,
            "entry": fill,
            "fill": fill,
            "fee": fee,
            "pnl": None,
            "strategy": s["owner"],
        }

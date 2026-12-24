import random
import statistics

from risk import execute

MARKETS = {
    "Mixed": (0, 0.009),
    "Bull": (0.002, 0.009),
    "Bear": (-0.002, 0.009),
    "Sideways": (0, 0.003),
    "Crash": (0.0005, 0.008),
    "Volatile": (0, 0.035),
    "Thin": (0, 0.014),
}
DEFAULT = {
    "capital": 100,
    "market": "Mixed",
    "seed": 42,
    "exposure": 25,
    "drawdown": 8,
    "loss": 5,
}


def initial(c):
    return {
        "config": c,
        "cash": c["capital"],
        "peak": c["capital"],
        "units": 0,
        "basis": 0,
        "entry": 0,
        "drawdown": 0,
        "locked": False,
        "pending": "Wait",
        "leader": "Cash",
        "prices": [],
        "scores": {"Cash": 0, "Trend 5": 0, "Trend 12": 0, "Reversal": 0},
        "signals": {},
        "tick": 0,
        "status": "Paused",
        "equity": c["capital"],
    }


def step(s, observed=None):
    c = s["config"]
    i = s["tick"]
    market = c["market"]
    regime = (
        ["Bull", "Sideways", "Bear", "Volatile", "Thin", "Crash"][i // 60 % 6]
        if market == "Mixed"
        else market
    )
    prev = s["prices"][-1] if i else 10
    if observed is None:
        mu, sigma = MARKETS[regime]
        change = random.Random(c["seed"] * 100000000 + i).gauss(mu, sigma)
        if regime == "Crash" and i % 60 == 32:
            change = -0.21
        price = max(0.01, prev * (1 + change))
    else:
        price = observed
    half_spread, slippage = (0.004, 0.002) if regime == "Thin" else (0.0005, 0.0003)
    spread = half_spread + slippage
    prior = s["pending"]
    trade = execute(s, price, spread)
    # Update discounted shadow returns using only previously observed positions.
    for name, held in s.get("shadow", {}).items():
        s["scores"][name] = 0.97 * s["scores"][name] + held * (price / prev - 1)
    prices = s["prices"] = (s["prices"] + [price])[-20:]
    move = price / statistics.mean(prices) - 1
    signals = {
        "Trend 5": price > statistics.mean(prices[-5:]),
        "Trend 12": price > statistics.mean(prices[-12:]),
        "Reversal": move < -0.01,
        "Cash": False,
    }
    for name, held in s["signals"].items():
        if held != s.get("shadow", {}).get(name, False):
            s["scores"][name] -= spread + 0.001
    leader = max(s["scores"], key=s["scores"].get)
    votes = sum(signals.values())
    action = "Exit" if not signals[leader] else "Buy"
    if len(prices) < 12:
        action = "Wait"
    if s["locked"]:
        action = "Exit"
    equity = s["cash"] + s["units"] * price
    s["peak"] = max(s["peak"], equity)
    s["drawdown"] = max(s["drawdown"], 1 - equity / s["peak"])
    s.update(
        tick=i + 1,
        equity=equity,
        shadow=s["signals"],
        signals=signals,
        leader=leader,
        pending=action,
        regime=regime,
    )
    reason = f"{leader} leads · {votes}/3 long signals · {move:+.2%} vs mean"
    if s["locked"]:
        reason = "Risk lock · liquidation only"
    if s["locked"] and not s["units"]:
        s["status"] = "Stopped"
    return {
        "tick": i + 1,
        "price": price,
        "halfSpread": half_spread,
        "slippage": slippage,
        "equity": equity,
        "exposure": s["units"] * price / equity,
        "decision": action,
        "reason": reason,
        "previous": prior,
        "trade": trade,
        "leader": leader,
        "scores": s["scores"].copy(),
        "regime": regime,
        "drawdown": s["drawdown"],
    }

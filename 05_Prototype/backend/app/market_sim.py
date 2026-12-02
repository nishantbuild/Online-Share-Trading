"""Simulated Market Data Generator & Live Price Tick Engine."""
import math
import random
from datetime import datetime, timedelta


TIMEFRAME_SPECS = {
    "1D": (24, timedelta(minutes=15), 0.0045),
    "1W": (28, timedelta(hours=6), 0.011),
    "1M": (30, timedelta(days=1), 0.018),
    "6M": (26, timedelta(days=7), 0.035),
    "1Y": (52, timedelta(days=7), 0.055),
}


def generate_ohlcv_series(stock_id: int, current_price: float, timeframe: str, seed_offset: int = 0) -> list[dict]:
    """Generate deterministic realistic OHLCV series ending at current_price."""
    points_count, step, vol_scale = TIMEFRAME_SPECS[timeframe]
    rng = random.Random(stock_id * 1009 + sum(ord(c) for c in timeframe) + seed_offset)

    now = datetime(2026, 4, 3, 15, 30)
    # Build backwards from current_price so final close matches current_price
    closes = [float(current_price)]
    for i in range(points_count - 1):
        drift = math.sin((stock_id + i) * 0.45) * (vol_scale * 0.25)
        shock = rng.uniform(-vol_scale, vol_scale)
        prev = closes[-1] / max(0.2, 1.0 + drift + shock)
        closes.append(round(max(10.0, prev), 2))
    closes.reverse()

    series = []
    start_time = now - step * (points_count - 1)
    for idx, close_p in enumerate(closes):
        ts = start_time + step * idx
        open_p = closes[idx - 1] if idx > 0 else round(close_p * (1 + rng.uniform(-0.006, 0.006)), 2)
        spread = abs(close_p - open_p) + close_p * rng.uniform(0.002, 0.009)
        high_p = round(max(open_p, close_p) + spread * rng.uniform(0.2, 0.7), 2)
        low_p = round(max(1.0, min(open_p, close_p) - spread * rng.uniform(0.2, 0.7)), 2)
        volume = int(rng.randint(80_000, 1_400_000) * (1.2 if idx == points_count - 1 else 1.0))
        fmt = "%H:%M" if timeframe == "1D" else ("%d %b %H:%M" if timeframe == "1W" else "%d %b %Y")
        series.append({
            "timestamp": ts.strftime(fmt),
            "iso_time": ts.isoformat(),
            "open_price": round(open_p, 2),
            "high_price": high_p,
            "low_price": low_p,
            "close_price": round(close_p, 2),
            "volume": volume,
        })
    return series


def compute_simulated_indices(stocks: list[dict]) -> list[dict]:
    """Compute realistic simulated Indian market indices anchored to active stock movements."""
    if not stocks:
        return []
    avg_chg_pct = sum(
        ((s["current_price"] - s["previous_close"]) / s["previous_close"]) * 100.0
        for s in stocks
    ) / len(stocks)

    bank_stocks = [s for s in stocks if "Bank" in s["sector"]]
    bank_chg_pct = (
        sum(((s["current_price"] - s["previous_close"]) / s["previous_close"]) * 100.0 for s in bank_stocks)
        / len(bank_stocks)
        if bank_stocks
        else avg_chg_pct
    )

    it_stocks = [s for s in stocks if "IT" in s["sector"]]
    it_chg_pct = (
        sum(((s["current_price"] - s["previous_close"]) / s["previous_close"]) * 100.0 for s in it_stocks)
        / len(it_stocks)
        if it_stocks
        else avg_chg_pct
    )

    def make_idx(name: str, base: float, pct: float) -> dict:
        val = round(base * (1.0 + pct / 100.0), 2)
        chg = round(val - base, 2)
        return {"name": name, "value": val, "change": chg, "change_percent": round(pct, 2)}

    return [
        make_idx("NIFTY 50 (Sim)", 24180.50, avg_chg_pct),
        make_idx("SENSEX (Sim)", 79640.25, avg_chg_pct * 0.96),
        make_idx("NIFTY BANK (Sim)", 51820.40, bank_chg_pct),
        make_idx("NIFTY IT (Sim)", 41290.15, it_chg_pct),
    ]

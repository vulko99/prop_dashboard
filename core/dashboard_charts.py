"""Serialize trade/risk data for dashboard Chart.js visualizations."""

from __future__ import annotations

import hashlib
from decimal import Decimal
from typing import Any

from .models import TradeHistory, TradingAccount


def _prng(seed: str) -> list[int]:
    h = int(hashlib.sha256(seed.encode()).hexdigest()[:12], 16)
    vals = []
    for _ in range(24):
        h = (h * 1103515245 + 12345) & 0x7FFFFFFF
        vals.append(h)
    return vals


def _synthetic_equity_path(
    account_id: str, start: float, end: float, steps: int = 16
) -> tuple[list[str], list[float]]:
    """Smooth path so the line chart is never a degenerate two-point flat segment."""
    noise = _prng(account_id or "default")
    labels: list[str] = []
    values: list[float] = []
    span = max(abs(end - start), 1.0)
    micro = span * 0.002
    for i in range(steps + 1):
        t = i / steps
        ease = t * t * (3 - 2 * t)
        base = start + (end - start) * ease
        w = (noise[i % len(noise)] / 0x7FFFFFFF - 0.5) * micro
        labels.append("Open" if i == 0 else (f"+{i * 4}m" if i < steps else "Live book"))
        values.append(round(base + w, 2))
    labels[-1] = "Live book"
    values[-1] = round(end, 2)
    return labels, values


def _synthetic_trade_bars(account_id: str) -> tuple[list[str], list[float]]:
    rng = _prng("bars-" + (account_id or "x"))
    labels = [f"Fill {i + 1}" for i in range(8)]
    vals = []
    for i in range(8):
        v = (rng[i] % 701) - 350
        vals.append(float(v))
    return labels, vals


def build_dashboard_charts(
    account: TradingAccount,
    current_equity: Decimal,
    usage_ratio_pct: float,
) -> dict[str, Any]:
    trades_chrono = list(
        TradeHistory.objects.filter(trading_account=account)
        .order_by("timestamp")
        .values("symbol", "profit", "timestamp")[:300]
    )
    recent_bars = list(
        TradeHistory.objects.filter(trading_account=account)
        .order_by("-timestamp")
        .values("symbol", "profit")[:24]
    )
    recent_bars.reverse()

    start = float(account.starting_day_balance or Decimal("0"))
    cur = float(current_equity)
    synthetic_equity = False
    synthetic_bars = False

    if trades_chrono:
        labels_eq = ["Open"]
        run = start
        data_eq = [round(run, 2)]
        for row in trades_chrono:
            run += float(row["profit"])
            ts = row["timestamp"]
            labels_eq.append(ts.strftime("%b %d %H:%M"))
            data_eq.append(round(run, 2))
        if len(data_eq) and abs(data_eq[-1] - cur) > 0.005:
            labels_eq.append("Live book")
            data_eq.append(round(cur, 2))
    else:
        labels_eq, data_eq = _synthetic_equity_path(account.account_id, start, cur)
        synthetic_equity = True

    bar_labels = [str(r["symbol"])[:10] for r in recent_bars]
    bar_pnl = [float(r["profit"]) for r in recent_bars]
    if not bar_pnl:
        bar_labels, bar_pnl = _synthetic_trade_bars(account.account_id)
        synthetic_bars = True

    wins = losses = flats = 0
    for row in trades_chrono:
        p = float(row["profit"])
        if p > 0:
            wins += 1
        elif p < 0:
            losses += 1
        else:
            flats += 1

    winloss_placeholder = False
    if wins == 0 and losses == 0 and flats == 0:
        winloss_placeholder = True

    decided = wins + losses
    win_rate = round(100 * wins / decided, 1) if decided else None

    envelope_used = max(0.0, min(float(usage_ratio_pct), 150.0))
    envelope_cap = 100.0
    envelope_remain = max(0.0, envelope_cap - min(envelope_used, envelope_cap))

    funded = float(account.balance or Decimal("0"))
    if funded > 0:
        dd_used_pct = max(0.0, (funded - cur) / funded * 100)
    else:
        dd_used_pct = 0.0
    total_lim = float(account.total_loss_limit_percent or Decimal("0"))
    dd_budget_remain = max(0.0, total_lim - dd_used_pct)

    return {
        "meta": {
            "syntheticEquity": synthetic_equity,
            "syntheticBars": synthetic_bars,
            "winLossPlaceholder": winloss_placeholder,
        },
        "equityCurve": {"labels": labels_eq, "values": data_eq},
        "tradeBars": {"labels": bar_labels, "values": bar_pnl},
        "winLoss": {"wins": wins, "losses": losses, "flat": flats},
        "dailyRing": {
            "used": round(min(envelope_used, 100), 2),
            "remaining": round(envelope_remain, 2),
        },
        "drawdownRing": {
            "used": round(min(dd_used_pct, 100), 2),
            "remaining": round(min(dd_budget_remain, 100), 2),
            "limit_pct": round(total_lim, 2),
        },
        "kpis": {
            "trade_count": len(trades_chrono),
            "win_rate": win_rate,
            "wins": wins,
            "losses": losses,
        },
    }

from agents.utils import round_qty

def size_position(equity, entry, stop, price, max_alloc_pct=50.0, risk_pct=1.0):
    risk_cap = equity * (risk_pct/100.0)
    per_unit_risk = max(entry - stop, 0.0001)
    qty = risk_cap / per_unit_risk
    # allocation cap
    max_qty_by_alloc = (equity * (max_alloc_pct/100.0)) / price
    qty = min(qty, max_qty_by_alloc)
    return max(0.0, round_qty(qty, 0.001))

def can_trade(today_loss_pct, daily_drawdown_pct):
    return today_loss_pct < daily_drawdown_pct

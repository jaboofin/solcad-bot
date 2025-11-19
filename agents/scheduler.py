import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

import asyncio, logging, os
from datetime import datetime, timezone

import pandas as pd

from agents.utils import load_settings, load_env
from agents.data_agent import fetch_candles
from agents.strategy_agent import compute_indicators, signal
from agents.risk_manager import size_position, can_trade
from agents.execution_agent import ExecutionAgent
from agents.logger import log_trade, log_equity

# Logging to file and console
os.makedirs("data", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.FileHandler("data/bot.log"), logging.StreamHandler()]
)
log = logging.getLogger("bot")


async def main_loop():
    cfg = load_settings()
    env = load_env()

    paper = bool(cfg.get("paper_trading", True))
    pair = cfg["kraken_pair"]           # e.g., "SOLCAD"
    tf = cfg["timeframe"]               # e.g., "15m"
    interval = int(tf.replace("m", "")) if tf.endswith("m") else 15
    poll = int(cfg.get("poll_seconds", 30))
    equity = float(cfg.get("equity_start_cad", 200.0))
    db = cfg["database"]

    exec_agent = ExecutionAgent(env.get("KRAKEN_KEY"), env.get("KRAKEN_SECRET"), paper=paper)

    # Daily drawdown tracking
    day_open_equity = equity
    day_key = datetime.now(timezone.utc).date()

    log.info(f"Bot started. Paper={paper} Pair={pair} Equity={equity} Interval={interval}m")

    while True:
        log.info("Loop tick")
        try:
            # Reset daily limits at UTC midnight
            utc_now = datetime.now(timezone.utc)
            if utc_now.date() != day_key:
                day_key = utc_now.date()
                day_open_equity = equity
                log.info("New UTC day. Resetting daily drawdown counters.")

            # Fetch candles
            df = await fetch_candles(pair, interval_min=interval)
            if df is None or len(df) < 60:
                log.info("Not enough candles yet.")
                await asyncio.sleep(poll)
                continue

            ind = compute_indicators(df, cfg["ema_fast"], cfg["ema_slow"], cfg["rsi_len"], cfg["atr_len"])
            sig = signal(ind)

            # Compute today loss %
            today_loss_pct = max(0.0, (day_open_equity - equity) / max(1e-6, day_open_equity) * 100.0)
            tradable = can_trade(today_loss_pct, cfg["daily_drawdown_pct"])

            price = float(ind["close"].iloc[-1])
            # Always log equity with last price for dashboard charts
            log_equity(db, equity, last_price=price)

            if sig["side"] == "buy" and tradable:
                qty = size_position(
                    equity=equity,
                    entry=sig["entry"],
                    stop=sig["stop"],
                    price=price,
                    max_alloc_pct=cfg["max_equity_alloc_pct"],
                    risk_pct=cfg["risk_per_trade_pct"]
                )
                min_notional = 4  # safety floor; adjust if Kraken minimum differs
                if qty * price >= min_notional and qty > 0:
                    log.info(f"BUY qty={qty} @ {price:.4f} stop={sig['stop']:.4f} tp={sig['tp']:.4f}")
                    res = exec_agent.market_buy(pair, qty)
                    log_trade(db, "buy", qty, sig["entry"], sig["stop"], sig["tp"], status="filled", txid=res["txid"])
                    # Brackets (paper mode no-ops)
                    exec_agent.place_stop(pair, qty, sig["stop"])
                    exec_agent.place_tp(pair, qty, sig["tp"])
                    # Deduct estimated fees
                    est_fee = price * qty * 0.0026
                    equity -= est_fee
                else:
                    log.info("Signal but size below minimum notional.")
            else:
                if not tradable:
                    log.info("Daily drawdown reached. Pausing entries until UTC midnight.")
                else:
                    log.info("No trade signal.")

            await asyncio.sleep(poll)

        except Exception as e:
            log.error("Error: %s", e)
            await asyncio.sleep(poll)


if __name__ == "__main__":
    asyncio.run(main_loop())

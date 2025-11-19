import pandas as pd
import numpy as np
from ta.trend import EMAIndicator
from ta.momentum import RSIIndicator
from ta.volatility import AverageTrueRange

def compute_indicators(df: pd.DataFrame, ema_fast: int, ema_slow: int, rsi_len: int, atr_len: int):
    df = df.copy()
    df["ema_fast"] = EMAIndicator(close=df["close"], window=ema_fast).ema_indicator()
    df["ema_slow"] = EMAIndicator(close=df["close"], window=ema_slow).ema_indicator()
    df["rsi"] = RSIIndicator(close=df["close"], window=rsi_len).rsi()
    atr = AverageTrueRange(high=df["high"], low=df["low"], close=df["close"], window=atr_len)
    df["atr"] = atr.average_true_range()
    return df

def signal(df: pd.DataFrame):
    row = df.iloc[-1]
    cond_trend = row.ema_fast > row.ema_slow
    cond_rsi = 45 <= row.rsi <= 65
    cond_close = row.close > row.ema_fast
    vol_ok = (row.high - row.low) <= 2 * row.atr
    if all([cond_trend, cond_rsi, cond_close, vol_ok]):
        entry = float(row.close)
        stop = float(entry - 1.5 * row.atr)
        tp = float(entry + 2.0 * row.atr)
        return {"side": "buy", "entry": entry, "stop": stop, "tp": tp, "atr": float(row.atr)}
    return {"side": "flat"}

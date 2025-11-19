import asyncio, pandas as pd, datetime as dt
from aiohttp import ClientSession

KRAKEN_OHLC = "https://api.kraken.com/0/public/OHLC"

async def fetch_candles(pair: str, interval_min: int = 15, since: int | None = None):
    params = {"pair": pair, "interval": interval_min}
    if since: params["since"] = since
    async with ClientSession() as s:
        async with s.get(KRAKEN_OHLC, params=params, timeout=20) as r:
            j = await r.json()
            if j.get("error"): raise RuntimeError(j["error"])
            key = list(j["result"].keys())[0]
            rows = j["result"][key]
            df = pd.DataFrame(rows, columns=[
                "time","open","high","low","close","vwap","volume","count"
            ])
            for c in ["open","high","low","close","vwap","volume"]:
                df[c] = pd.to_numeric(df[c], errors="coerce")
            df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
            return df

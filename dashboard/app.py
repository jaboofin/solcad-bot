import sqlite3, pandas as pd, numpy as np
import streamlit as st

DB = "data/trades.db"
LOG_PATH = "data/bot.log"

st.set_page_config(page_title="SOL/CAD Bot", layout="wide")
st.title("SOL/CAD Trading Bot")

@st.cache_data(ttl=10)
def load_trades():
    conn = sqlite3.connect(DB)
    try:
        df = pd.read_sql_query("SELECT * FROM trades ORDER BY id DESC LIMIT 200", conn)
    finally:
        conn.close()
    return df

@st.cache_data(ttl=10)
def load_equity():
    conn = sqlite3.connect(DB)
    try:
        df = pd.read_sql_query("SELECT ts, equity, last_price FROM equity ORDER BY ts", conn)
    finally:
        conn.close()
    return df

@st.cache_data(ttl=10)
def load_price_series():
    df = load_equity()
    if df.empty or "last_price" not in df.columns:
        return pd.DataFrame()
    out = df[["ts","last_price"]].dropna().rename(columns={"last_price":"price"})
    out["ts"] = pd.to_datetime(out["ts"], unit="ms")
    return out

def compute_indicators_on_price(df, ema_fast=20, ema_slow=50, rsi_len=14):
    if df.empty:
        return df
    s = df["price"].astype(float)
    df = df.copy()
    df["ema_fast"] = s.ewm(span=ema_fast, adjust=False).mean()
    df["ema_slow"] = s.ewm(span=ema_slow, adjust=False).mean()
    delta = s.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/rsi_len, min_periods=rsi_len).mean()
    avg_loss = loss.ewm(alpha=1/rsi_len, min_periods=rsi_len).mean()
    rs = avg_gain / (avg_loss.replace(0, np.nan))
    df["rsi"] = 100 - (100 / (1 + rs))
    return df

def tail_log(path, n=500, max_bytes=200_000):
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            if size > max_bytes:
                f.seek(-max_bytes, 2)
            else:
                f.seek(0)
            data = f.read().decode(errors="ignore")
        lines = data.splitlines()[-min(n, 2000):]
        return "\n".join(lines)
    except FileNotFoundError:
        return "Log file not found yet. Start the bot to generate data."
    except Exception as e:
        return f"Error reading log: {e}"

tab1, tab2, tab3 = st.tabs(["Overview", "Indicators", "Log"])

with tab1:
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Recent Trades")
        try:
            tdf = load_trades()
            if len(tdf)==0:
                st.info("No trades yet.")
            else:
                st.dataframe(tdf.head(50), use_container_width=True)
        except Exception as e:
            st.error(f"Trades load error: {e}")

    with col2:
        st.subheader("Equity Curve")
        try:
            edf = load_equity()
            if len(edf)==0:
                st.info("No equity data yet.")
            else:
                edf["ts"] = pd.to_datetime(edf["ts"], unit="ms")
                st.line_chart(edf.set_index("ts")["equity"])
        except Exception as e:
            st.error(f"Equity load error: {e}")

with tab2:
    st.subheader("Price with EMA20/50 and RSI")
    ps = load_price_series()
    if ps.empty:
        st.info("No price series yet. The bot will start logging last prices once it runs a loop.")
    else:
        ps = compute_indicators_on_price(ps)
        left, right = st.columns([3,1])
        with left:
            chart_df = ps[["ts", "price", "ema_fast", "ema_slow"]].set_index("ts")
            st.line_chart(chart_df)
        with right:
            rsi_df = ps[["ts","rsi"]].set_index("ts")
            st.line_chart(rsi_df)

with tab3:
    st.subheader("Bot Log (tail)")
    st.caption("Last lines of data/bot.log (auto-refreshes ~every 10s)")
    st.code(tail_log(LOG_PATH, n=500), language="log")

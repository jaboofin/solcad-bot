import sqlite3, os
os.makedirs("data", exist_ok=True)
conn = sqlite3.connect("data/trades.db")
cur = conn.cursor()
cur.execute("""CREATE TABLE IF NOT EXISTS trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER, side TEXT, qty REAL, entry REAL, stop REAL, tp REAL,
    status TEXT, txid TEXT, notes TEXT
)""")
cur.execute("""CREATE TABLE IF NOT EXISTS equity (
    ts INTEGER, equity REAL
)""")
cur.execute("""CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts INTEGER, side TEXT, qty REAL, price REAL, type TEXT, status TEXT, ref TEXT
)""")
conn.commit(); conn.close()
print("DB initialized at data/trades.db")

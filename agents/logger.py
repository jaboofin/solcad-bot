from agents.utils import db_conn, now_ms

def log_trade(db, side, qty, entry, stop, tp, status="new", txid="", notes=""):
    with db_conn(db) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts INTEGER, side TEXT, qty REAL, entry REAL, stop REAL, tp REAL,
            status TEXT, txid TEXT, notes TEXT
        )""")
        conn.execute("""INSERT INTO trades (ts, side, qty, entry, stop, tp, status, txid, notes)
                        VALUES (?,?,?,?,?,?,?,?,?)""",
                     (now_ms(), side, qty, entry, stop, tp, status, txid, notes))

def log_equity(db, equity, last_price=None):
    with db_conn(db) as conn:
        try:
            conn.execute("ALTER TABLE equity ADD COLUMN last_price REAL")
        except Exception:
            pass
        conn.execute("""INSERT INTO equity (ts, equity, last_price)
                        VALUES (?,?,?)""", (now_ms(), equity, last_price))

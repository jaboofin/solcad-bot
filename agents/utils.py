import os, time, math, sqlite3, yaml
from contextlib import contextmanager

def load_settings():
    with open("config/settings.yaml", "r") as f:
        return yaml.safe_load(f)

def load_env():
    env = {}
    path = "config/secrets.env"
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line=line.strip()
                if not line or line.startswith("#") or "=" not in line: continue
                k,v = line.split("=",1)
                env[k.strip()] = v.strip()
    return env

@contextmanager
def db_conn(db_path):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.execute("""CREATE TABLE IF NOT EXISTS trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts INTEGER, side TEXT, qty REAL, entry REAL, stop REAL, tp REAL,
        status TEXT, txid TEXT, notes TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS equity (
        ts INTEGER, equity REAL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts INTEGER, side TEXT, qty REAL, price REAL, type TEXT, status TEXT, ref TEXT
    )""")
    yield conn
    conn.commit()
    conn.close()

def now_ms(): return int(time.time()*1000)

def round_qty(qty, step=0.001):
    return math.floor(qty/step)*step

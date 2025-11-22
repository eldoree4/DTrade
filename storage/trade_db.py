import sqlite3
import threading
import time
import os

class TradeDB:
    def __init__(self, db_path='data/trades.db'):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False, isolation_level=None)
        self._conn.execute('PRAGMA journal_mode=WAL;')
        self._conn.execute('PRAGMA synchronous=NORMAL;')
        self._create()

    def _create(self):
        with self._lock:
            cur = self._conn.cursor()
            cur.execute('''
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL,
                    timestamp TEXT,
                    symbol TEXT,
                    side TEXT,
                    qty REAL,
                    entry REAL,
                    exit REAL,
                    pnl REAL,
                    reason TEXT
                )
            ''')
            cur.execute('CREATE INDEX IF NOT EXISTS idx_ts ON trades(ts)')
            self._conn.commit()

    def log_trade(self, t: dict):
        with self._lock:
            cur = self._conn.cursor()
            cur.execute('INSERT INTO trades (ts,timestamp,symbol,side,qty,entry,exit,pnl,reason) VALUES (?,?,?,?,?,?,?,?,?)', (
                t.get('ts', time.time()), t.get('timestamp'), t.get('symbol'), t.get('side'), t.get('qty'), t.get('entry'), t.get('exit'), t.get('pnl'), t.get('reason','')
            ))
            self._conn.commit()

    def fetch_recent(self, limit=100):
        with self._lock:
            cur = self._conn.cursor()
            cur.execute('SELECT timestamp,symbol,side,qty,entry,exit,pnl FROM trades ORDER BY ts DESC LIMIT ?', (limit,))
            return cur.fetchall()

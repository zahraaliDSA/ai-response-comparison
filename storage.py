import json
import sqlite3
from pathlib import Path
from contextlib import contextmanager

DB = Path(__file__).parent / 'data' / 'comparisons.sqlite3'

@contextmanager
def connection(path=DB):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    try:
        with conn:
            conn.execute('''CREATE TABLE IF NOT EXISTS comparisons (
                id TEXT PRIMARY KEY, created_at TEXT NOT NULL, mode TEXT NOT NULL,
                payload TEXT NOT NULL)''')
            yield conn
    finally:
        conn.close()


def save(record, path=DB):
    with connection(path) as conn:
        conn.execute('INSERT OR IGNORE INTO comparisons VALUES (?, ?, ?, ?)',
                     (record['id'], record['created_at'], record['mode'],
                      json.dumps(record, ensure_ascii=False)))


def history(path=DB):
    with connection(path) as conn:
        return [json.loads(row[0]) for row in conn.execute(
            'SELECT payload FROM comparisons ORDER BY created_at DESC')]

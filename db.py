import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "bilhandel.db"


def get_conn() -> sqlite3.Connection:
    return sqlite3.connect(str(DB_PATH))


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS bought_cars "
            "(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS stock_cars "
            "(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS sold_cars "
            "(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT NOT NULL)"
        )
        conn.commit()


def load_table(table: str) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(f"SELECT id, data FROM {table} ORDER BY id").fetchall()
    result = []
    for row_id, data_json in rows:
        d = json.loads(data_json)
        d["_db_id"] = row_id
        result.append(d)
    return result


def insert_row(table: str, data: dict) -> int:
    clean = {k: v for k, v in data.items() if k != "_db_id"}
    with get_conn() as conn:
        cur = conn.execute(f"INSERT INTO {table} (data) VALUES (?)", (json.dumps(clean),))
        conn.commit()
        return cur.lastrowid or 0


def delete_row(table: str, row_id: int) -> None:
    with get_conn() as conn:
        conn.execute(f"DELETE FROM {table} WHERE id = ?", (row_id,))
        conn.commit()

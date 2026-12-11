import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "icy_tower_2.db"


def get_connection():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn
    except sqlite3.Error as e:
        print(f"Chyba připojení k SQLite: {e}")
        return None
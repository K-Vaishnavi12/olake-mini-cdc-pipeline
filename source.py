import json
import random
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def connect(db_path="cdc.db"):
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize(db_path="cdc.db", reset=False):
    path = Path(db_path)
    if reset and path.exists():
        path.unlink()
    connection = connect(db_path)
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, name TEXT, email TEXT
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY, user_id INTEGER, amount REAL, status TEXT
        );
        CREATE TABLE IF NOT EXISTS changes (
            change_id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_name TEXT NOT NULL, op TEXT NOT NULL, row_id INTEGER NOT NULL,
            payload TEXT NOT NULL, timestamp TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS checkpoint (last_change_id INTEGER NOT NULL);
    """)
    if connection.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        connection.executemany(
            "INSERT INTO users VALUES (?, ?, ?)",
            [(i, f"User {i}", f"user{i}@example.com") for i in range(1, 51)],
        )
    if connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
        connection.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?)",
            [(i, (i - 1) % 50 + 1, round(10 + i * 1.25, 2), "pending") for i in range(1, 201)],
        )
    if connection.execute("SELECT COUNT(*) FROM checkpoint").fetchone()[0] == 0:
        connection.execute("INSERT INTO checkpoint VALUES (0)")
    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize(reset=True)
    print("Initialized cdc.db with 50 users and 200 orders")

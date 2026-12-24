import json
import random
import sqlite3
from datetime import datetime, timezone

from source import connect, initialize


def _columns(connection, table):
    return [row[1] for row in connection.execute(f'PRAGMA table_info("{table}")')]


def _record(connection, table, op, row_id, payload):
    connection.execute(
        "INSERT INTO changes (table_name, op, row_id, payload, timestamp) VALUES (?, ?, ?, ?, ?)",
        (table, op, row_id, json.dumps(payload, sort_keys=True), datetime.now(timezone.utc).isoformat()),
    )


def apply_random_changes(db_path="cdc.db", count=50, seed=17):
    initialize(db_path)
    rng = random.Random(seed)
    connection = connect(db_path)
    applied = []
    for n in range(count):
        table = rng.choice(["users", "orders"])
        columns = _columns(connection, table)
        rows = connection.execute(f'SELECT * FROM "{table}"').fetchall()
        op = rng.choice(["insert", "update", "delete"])
        if op == "insert" or not rows:
            row_id = connection.execute(f'SELECT COALESCE(MAX(id), 0) + 1 FROM "{table}"').fetchone()[0]
            if table == "users":
                payload = {"id": row_id, "name": f"New User {n}", "email": f"new{n}@example.com"}
            else:
                payload = {"id": row_id, "user_id": rng.randint(1, 50), "amount": round(rng.uniform(5, 500), 2), "status": "pending"}
            for column in columns:
                payload.setdefault(column, None)
            names = ", ".join(f'"{c}"' for c in payload)
            marks = ", ".join("?" for _ in payload)
            connection.execute(f'INSERT INTO "{table}" ({names}) VALUES ({marks})', list(payload.values()))
            op = "insert"
        elif op == "update":
            row = dict(rng.choice(rows))
            row_id = row["id"]
            payload = dict(row)
            if table == "users":
                payload["name"] = f"Changed {n}"
                payload["email"] = f"changed{n}@example.com"
            else:
                payload["amount"] = round(payload["amount"] + 3.5, 2)
                payload["status"] = rng.choice(["pending", "shipped", "complete"])
            assignments = ", ".join(f'"{c}" = ?' for c in payload if c != "id")
            connection.execute(f'UPDATE "{table}" SET {assignments} WHERE id = ?', [payload[c] for c in payload if c != "id"] + [row_id])
        else:
            row_id = rng.choice(rows)["id"]
            payload = {}
            connection.execute(f'DELETE FROM "{table}" WHERE id = ?', (row_id,))
        _record(connection, table, op, row_id, payload)
        applied.append((table, op, row_id, payload))
    connection.commit()
    connection.close()
    return applied


if __name__ == "__main__":
    changes = apply_random_changes()
    print(f"Recorded {len(changes)} random changes")

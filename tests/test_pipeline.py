import json
import sqlite3
from pathlib import Path

import pandas as pd

from cdc import apply_random_changes
from source import connect, initialize
from sync import sync
from verify import verify


def setup(tmp_path):
    db = tmp_path / "test.db"
    out = tmp_path / "output"
    initialize(db, reset=True)
    return db, out


def test_checkpoint_prevents_duplicates(tmp_path):
    db, out = setup(tmp_path)
    apply_random_changes(db, count=10, seed=1)
    assert sync(db, out) == 10
    files_before = sorted(str(p) for p in out.rglob("*.parquet"))
    assert sync(db, out) == 0
    assert sorted(str(p) for p in out.rglob("*.parquet")) == files_before


def test_delete_handling(tmp_path):
    db, out = setup(tmp_path)
    con = connect(db)
    con.execute("DELETE FROM users WHERE id = 1")
    con.execute("INSERT INTO changes (table_name, op, row_id, payload, timestamp) VALUES ('users','delete',1,'{}','2025-01-01T00:00:00+00:00')")
    con.commit()
    con.close()
    sync(db, out)
    assert verify(db, out, emit=False)
    latest = max((out / "users").glob("date=*/snapshot-*.parquet"), key=lambda p: int(p.stem.split("-")[-1]))
    assert 1 not in pd.read_parquet(latest)["id"].tolist()


def test_schema_drift_is_written_to_parquet(tmp_path):
    db, out = setup(tmp_path)
    con = connect(db)
    con.execute("ALTER TABLE users ADD COLUMN region TEXT")
    con.execute("UPDATE users SET region = 'west' WHERE id = 1")
    con.execute("INSERT INTO changes (table_name, op, row_id, payload, timestamp) VALUES ('users','update',1,?, '2025-01-01T00:00:00+00:00')", (json.dumps({"id": 1, "name": "User 1", "email": "user1@example.com", "region": "west"}),))
    con.commit()
    con.close()
    sync(db, out)
    snapshot = next((out / "users").glob("date=*/snapshot-*.parquet"))
    assert "region" in pd.read_parquet(snapshot).columns
    assert verify(db, out, emit=False)


def test_final_verification(tmp_path):
    db, out = setup(tmp_path)
    apply_random_changes(db, count=40, seed=4)
    sync(db, out)
    assert verify(db, out, emit=False)

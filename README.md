# Mini CDC Pipeline (SQLite -> Parquet)

A small, OLake-inspired change data capture (CDC) pipeline built with Codex for the OLake Community "Build With Codex" campaign.

## What it does

1. **`source.py`** creates a SQLite source database with `users` (50 rows) and `orders` (200 rows).
2. **`cdc.py`** applies random inserts, updates and deletes to the source and records each one in a `changes` table (table, operation, row id, JSON payload, timestamp).
3. **`sync.py`** reads only the changes after the saved checkpoint and writes them to partitioned Parquet files under `output/<table>/date=YYYY-MM-DD/`. It writes change-event files and a current-state snapshot. Re-running it does not create duplicates.
4. **Schema drift:** if a column is added to a source table, the new column appears in the Parquet output without crashing the sync.
5. **`verify.py`** rebuilds each table from the latest Parquet snapshot, compares it to the source, and prints row counts, changes per operation, and `PASS` or `FAIL`.
6. **`tests/`** has pytest tests for checkpoint/no-duplicates, delete handling, schema drift and final verification.
7. **`cdc_check.py`** is a simpler standalone version that replays a change log onto a replica table and checks it matches the source.

## Run it

```bash
pip install -r requirements.txt

python source.py     # create the source DB
python cdc.py        # apply 50 random changes
python sync.py       # sync changes to Parquet
python verify.py     # compare Parquet vs source -> PASS/FAIL

pytest               # run the tests
python cdc_check.py  # standalone replay check
```

## Sample output

```
Synced 50 changes      (first sync)
Synced 0 changes       (rerun, checkpoint prevents duplicates)
users: source=40, parquet=40
orders: source=208, parquet=208
Changes applied: insert=14, update=20, delete=16
PASS

4 passed
```

Last verified: 2026-12-25 (full pipeline run and pytest).

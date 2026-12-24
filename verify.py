import json
from pathlib import Path

import pandas as pd

from source import connect, initialize


def verify(db_path="cdc.db", output_dir="output", emit=True):
    initialize(db_path)
    connection = connect(db_path)
    counts = {}
    passed = True
    for table in ("users", "orders"):
        files = sorted((Path(output_dir) / table).glob("date=*/snapshot-*.parquet"))
        if not files:
            rebuilt = []
        else:
            latest = max(files, key=lambda p: int(p.stem.split("-")[-1]))
            rebuilt = pd.read_parquet(latest).sort_values("id").to_dict(orient="records")
        source_rows = [dict(row) for row in connection.execute(f'SELECT * FROM "{table}" ORDER BY id')]
        normalized = [
            {key: (None if pd.isna(value) else value) for key, value in row.items()}
            for row in rebuilt
        ]
        counts[table] = (len(source_rows), len(normalized))
        if source_rows != normalized:
            passed = False

    op_counts = {op: connection.execute("SELECT COUNT(*) FROM changes WHERE op = ?", (op,)).fetchone()[0] for op in ("insert", "update", "delete")}
    connection.close()
    if emit:
        for table, (source_count, rebuilt_count) in counts.items():
            print(f"{table}: source={source_count}, parquet={rebuilt_count}")
        print("Changes applied: " + ", ".join(f"{op}={n}" for op, n in op_counts.items()))
        print("PASS" if passed else "FAIL")
    return passed


if __name__ == "__main__":
    raise SystemExit(0 if verify() else 1)

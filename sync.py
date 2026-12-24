import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from source import connect, initialize

TABLES = ("users", "orders")


def _write_frame(frame, root, table, day, suffix):
    folder = Path(root) / table / f"date={day}"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{suffix}.parquet"
    frame.to_parquet(path, index=False)
    return path


def sync(db_path="cdc.db", output_dir="output"):
    initialize(db_path)
    connection = connect(db_path)
    checkpoint = connection.execute("SELECT last_change_id FROM checkpoint").fetchone()[0]
    changes = connection.execute(
        "SELECT * FROM changes WHERE change_id > ? ORDER BY change_id", (checkpoint,)
    ).fetchall()
    if not changes:
        connection.close()
        return 0

    day = datetime.fromisoformat(changes[-1]["timestamp"]).date().isoformat()
    event_rows = {table: [] for table in TABLES}
    for change in changes:
        table = change["table_name"]
        payload = json.loads(change["payload"])
        event_rows[table].append({
            "change_id": change["change_id"], "op": change["op"],
            "row_id": change["row_id"], "payload": change["payload"],
            "timestamp": change["timestamp"], **payload,
        })
    for table in TABLES:
        if event_rows[table]:
            _write_frame(
                pd.DataFrame(event_rows[table]), output_dir, table, day,
                f"changes-{changes[0]['change_id']}-{changes[-1]['change_id']}",
            )
        rows = [dict(row) for row in connection.execute(f'SELECT * FROM "{table}" ORDER BY id')]
        _write_frame(pd.DataFrame(rows), output_dir, table, day, f"snapshot-{changes[-1]['change_id']}")

    connection.execute("UPDATE checkpoint SET last_change_id = ?", (changes[-1]["change_id"],))
    connection.commit()
    connection.close()
    return len(changes)


if __name__ == "__main__":
    print(f"Synced {sync()} changes")

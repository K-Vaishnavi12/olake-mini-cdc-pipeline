import random
import sqlite3


def main():
    random.seed(42)
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT)")

    original_rows = [
        (user_id, f"User {user_id}", f"user{user_id}@example.com")
        for user_id in range(1, 21)
    ]
    connection.executemany(
        "INSERT INTO users (id, name, email) VALUES (?, ?, ?)", original_rows
    )
    row_count_before = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    change_log = []
    next_id = 21
    for change_number in range(50):
        existing_ids = [row[0] for row in connection.execute("SELECT id FROM users")]
        operations = ["insert"]
        if existing_ids:
            operations.extend(["update", "delete"])
        operation = random.choice(operations)

        if operation == "insert":
            user_id = next_id
            next_id += 1
            name = f"User {user_id}"
            email = f"user{user_id}@example.com"
            connection.execute(
                "INSERT INTO users (id, name, email) VALUES (?, ?, ?)",
                (user_id, name, email),
            )
            change_log.append(("insert", user_id, name, email))
        elif operation == "update":
            user_id = random.choice(existing_ids)
            name = f"Updated User {change_number}"
            email = f"updated{change_number}@example.com"
            connection.execute(
                "UPDATE users SET name = ?, email = ? WHERE id = ?",
                (name, email, user_id),
            )
            change_log.append(("update", user_id, name, email))
        else:
            user_id = random.choice(existing_ids)
            connection.execute("DELETE FROM users WHERE id = ?", (user_id,))
            change_log.append(("delete", user_id))

    source_rows = connection.execute(
        "SELECT id, name, email FROM users ORDER BY id"
    ).fetchall()

    connection.execute(
        "CREATE TABLE replica (id INTEGER PRIMARY KEY, name TEXT, email TEXT)"
    )
    connection.executemany(
        "INSERT INTO replica (id, name, email) VALUES (?, ?, ?)", original_rows
    )

    for change in change_log:
        if change[0] == "insert":
            _, user_id, name, email = change
            connection.execute(
                "INSERT INTO replica (id, name, email) VALUES (?, ?, ?)",
                (user_id, name, email),
            )
        elif change[0] == "update":
            _, user_id, name, email = change
            connection.execute(
                "UPDATE replica SET name = ?, email = ? WHERE id = ?",
                (name, email, user_id),
            )
        else:
            _, user_id = change
            connection.execute("DELETE FROM replica WHERE id = ?", (user_id,))

    replica_rows = connection.execute(
        "SELECT id, name, email FROM replica ORDER BY id"
    ).fetchall()
    row_count_after = len(replica_rows)
    passed = source_rows == replica_rows

    print(f"Rows before changes: {row_count_before}")
    print(f"Rows after changes: {row_count_after}")
    print(f"Changes applied: {len(change_log)}")
    print("PASS" if passed else "FAIL")

    connection.close()
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

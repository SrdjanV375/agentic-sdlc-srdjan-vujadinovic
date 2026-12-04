"""Prepare initial rooms for a local deployment."""

import os
import sqlite3

from cqrs_booking.app import _SCHEMA


def main():
    """Create the schema and add the initial rooms."""
    database = os.environ.get("DATABASE_PATH", "booking.db")
    connection = sqlite3.connect(database)
    try:
        connection.executescript(_SCHEMA)
        with connection:
            connection.executemany(
                "INSERT OR IGNORE INTO rooms (name) VALUES (?)",
                [("A",), ("B",)],
            )
    finally:
        connection.close()


if __name__ == "__main__":
    main()

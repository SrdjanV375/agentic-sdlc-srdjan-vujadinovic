"""Read-only queries for the local room and reservation overview."""

import sqlite3
from contextlib import closing
from pathlib import Path


class OverviewQueries:
    """Use a read-only connection; never create or modify booking data."""

    def __init__(self, database_path: str):
        self.database_uri = Path(database_path).resolve().as_uri() + "?mode=ro"

    def rooms(self) -> list[str]:
        with closing(sqlite3.connect(self.database_uri, uri=True)) as connection:
            return [
                row[0]
                for row in connection.execute("SELECT name FROM rooms ORDER BY name")
            ]

    def reservations(self, room: str | None = None) -> list[dict]:
        with closing(sqlite3.connect(self.database_uri, uri=True)) as connection:
            connection.row_factory = sqlite3.Row
            if room is None:
                rows = connection.execute(
                    "SELECT id, room_name, arrival, departure, client_id "
                    "FROM reservations ORDER BY arrival, id"
                )
            else:
                rows = connection.execute(
                    "SELECT id, room_name, arrival, departure, client_id "
                    "FROM reservations WHERE room_name = ? ORDER BY arrival, id",
                    (room,),
                )
            return [dict(row) for row in rows]

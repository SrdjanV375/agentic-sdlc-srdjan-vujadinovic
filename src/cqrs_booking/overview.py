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

    def reservations(
        self, room: str | None = None, client: str | None = None
    ) -> list[dict]:
        with closing(sqlite3.connect(self.database_uri, uri=True)) as connection:
            connection.row_factory = sqlite3.Row
            conditions = []
            params: list[str] = []
            if room:
                conditions.append("room_name = ?")
                params.append(room)
            if client:
                conditions.append("client_id = ?")
                params.append(client)
            where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
            query = (
                f"SELECT id, room_name, arrival, departure, client_id "  # nosec B608
                f"FROM reservations {where} ORDER BY arrival, id"
            )
            rows = connection.execute(query, params)
            return [dict(row) for row in rows]

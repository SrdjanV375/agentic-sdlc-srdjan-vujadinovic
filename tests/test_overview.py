"""Read-only room and reservation overview scenarios."""

import sqlite3
from contextlib import closing

from cqrs_booking.app import create_app_from_env


def test_overview_story_001_s1_rooms_are_sorted_and_read_only(tmp_path, monkeypatch):
    """OVERVIEW-STORY-001-S1: List actual rooms without changing stored data."""
    # GIVEN: Three rooms in a local database, inserted out of order.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    with closing(sqlite3.connect(database)) as connection:
        connection.executemany(
            "INSERT INTO rooms(name) VALUES (?)", [("C",), ("A",), ("B",)]
        )
        connection.commit()
        before = tuple(connection.iterdump())

        # WHEN: The user opens the room inventory.
        response = app.test_client().get("/rooms")

        # THEN: Every room appears in order and the database is unchanged.
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        assert body.index("<h2>A</h2>") < body.index("<h2>B</h2>")
        assert body.index("<h2>B</h2>") < body.index("<h2>C</h2>")
        assert "3 rooms" in body
        assert tuple(connection.iterdump()) == before

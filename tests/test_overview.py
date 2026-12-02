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


def test_overview_story_001_s3_query_failure_is_generic(tmp_path, monkeypatch):
    """OVERVIEW-STORY-001-S3: Query failures reveal no database details."""
    # GIVEN: An application whose overview database cannot be opened.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing" / "private.db"))

    # WHEN: A room or reservation overview is requested.
    response = app.test_client().get("/rooms")

    # THEN: A safe, recoverable error page is returned.
    assert response.status_code == 503
    body = response.get_data(as_text=True)
    assert "Unable to load the overview. Please try again." in body
    assert "private.db" not in body
    assert "OperationalError" not in body


def test_overview_story_001_s2_lists_bookings_safely(tmp_path, monkeypatch):
    """OVERVIEW-STORY-001-S2: Show who booked which room and dates safely."""
    # GIVEN: A new database with room A and no reservations.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    client = app.test_client()
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("INSERT INTO rooms(name) VALUES ('A')")
        connection.commit()
        empty = client.get("/reservations")
        assert empty.status_code == 200
        assert "No reservations yet" in empty.get_data(as_text=True)

        # WHEN: A real booking is made and the reservation overview is opened.
        booked = client.post(
            "/book",
            data={
                "room": "A",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "<script>guest</script>",
            },
        )
        assert "Booking Confirmed" in booked.get_data(as_text=True)
        before = tuple(connection.iterdump())
        response = client.get("/reservations")

        # THEN: Exact details and reference appear as text, without database writes.
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        for value in ("#1", "<td>A</td>", "2027-06-20", "2027-06-25"):
            assert value in body
        assert "&lt;script&gt;guest&lt;/script&gt;" in body
        assert "<script>guest</script>" not in body
        assert tuple(connection.iterdump()) == before

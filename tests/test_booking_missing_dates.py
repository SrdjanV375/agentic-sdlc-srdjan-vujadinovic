"""Booking validation when a caller bypasses HTML required fields."""

import sqlite3
from contextlib import closing

from cqrs_booking.app import create_app_from_env


def test_booking_be_001_1_s4_missing_dates_are_rejected(tmp_path, monkeypatch):
    """BOOKING-BE-001.1-S4: Missing dates return feedback without a transaction."""
    # GIVEN: An existing room and a valid client in an isolated application.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("INSERT INTO rooms VALUES ('A')")
        connection.commit()
        before = tuple(connection.iterdump())

    statements = []
    connect = sqlite3.connect

    def traced_connect(*args, **kwargs):
        connection = connect(*args, **kwargs)
        connection.set_trace_callback(statements.append)
        return connection

    monkeypatch.setattr(sqlite3, "connect", traced_connect)
    for missing in ("arrival", "departure"):
        data = dict(
            room="A",
            arrival="2027-06-20",
            departure="2027-06-25",
            client_identifier="AUDIT",
        )
        del data[missing]
        # WHEN: A direct POST omits one required date.
        response = app.test_client().post("/book", data=data)
        # THEN: User feedback replaces an HTTP 500 and no write is attempted.
        assert response.status_code == 200
        assert f"{missing.capitalize()} date is required." in response.text
        assert "Booking Confirmed" not in response.text
    assert not any(
        statement.lstrip().upper().startswith(("BEGIN", "INSERT", "UPDATE", "DELETE"))
        for statement in statements
    )
    with closing(connect(database)) as connection:
        assert tuple(connection.iterdump()) == before

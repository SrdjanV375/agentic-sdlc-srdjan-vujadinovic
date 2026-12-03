"""Safe booking failure before a write transaction is active."""

import sqlite3
from contextlib import closing

from cqrs_booking.app import create_app_from_env
from cqrs_booking.booking import create_command_service


def test_booking_be_001_1_s3_pretransaction_failure(tmp_path, monkeypatch, caplog):
    """BOOKING-BE-001.1-S3: Technical failure never becomes a rollback error."""
    # GIVEN: An initialized application and a connection that disallows writes.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    app = create_app_from_env()
    message = "Booking failed. Please try again."
    with closing(sqlite3.connect(database)) as connection:
        connection.execute("INSERT INTO rooms VALUES ('A')")
        connection.commit()
        before = tuple(connection.iterdump())
        connection.execute("PRAGMA query_only = ON")
        statements = []
        connection.set_trace_callback(statements.append)

        # WHEN: BEGIN fails before a transaction exists.
        result = create_command_service(connection).book_room(
            "A", "2027-06-20", "2027-06-25", "AUDIT"
        )
        # THEN: Generic failure, no invalid ROLLBACK, and unchanged data.
        assert result == {"success": False, "error": message}
        assert not connection.in_transaction
        assert not any(s.upper().startswith("ROLLBACK") for s in statements)
        assert tuple(connection.iterdump()) == before

        # AND: A failed room lookup also returns a controlled technical error.
        connection.execute("PRAGMA query_only = OFF")
        connection.execute("DROP TABLE rooms")
        connection.commit()
        result = create_command_service(connection).book_room(
            "A", "2027-06-20", "2027-06-25", "AUDIT"
        )
        assert result == {"success": False, "error": message}

    # AND: Failure to open the request database is safe at the HTTP boundary.
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing" / "private.db"))
    response = app.test_client().post(
        "/book",
        data=dict(
            room="A",
            arrival="2027-06-20",
            departure="2027-06-25",
            client_identifier="AUDIT",
        ),
    )
    assert response.status_code == 503
    assert message in response.text
    assert "private.db" not in response.text + caplog.text
    assert all(not record.exc_info for record in caplog.records)

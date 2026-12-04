"""The booking write registry must notify the read registry atomically."""

import sqlite3
from contextlib import closing
from datetime import date

from cqrs_booking.app import _SCHEMA
from cqrs_booking.availability import ReadRegistry
from cqrs_booking.booking import CommandService, WriteRegistry


def test_booking_be_001_1_s1_notifies_read_registry():
    """BOOKING-BE-001.1-S1: Update the actual read registry before COMMIT."""
    # GIVEN: A read-registry observer on the same real SQLite transaction.
    observations = []

    class ObservedReadRegistry(ReadRegistry):
        def record_reservation(self, room_name, arrival, departure):
            observations.append(
                (
                    self.connection.in_transaction,
                    self.connection.execute(
                        "SELECT COUNT(*) FROM reservations"
                    ).fetchone()[0],
                )
            )
            return super().record_reservation(room_name, arrival, departure)

    with closing(sqlite3.connect(":memory:")) as connection:
        connection.executescript(_SCHEMA)
        read_registry = ObservedReadRegistry(connection)
        service = CommandService(
            WriteRegistry(connection), read_registry, lambda _: True
        )

        # WHEN: A valid booking passes through the write registry.
        result = service.book_room("A", date(2027, 6, 20), date(2027, 6, 25), "AUDIT")

        # THEN: Exactly one notification occurs after insertion, before COMMIT.
        assert result["success"] is True
        assert observations == [(True, 1)]
        assert not connection.in_transaction
        assert connection.execute("SELECT * FROM availability").fetchall() == [
            ("A", "2027-06-20", "2027-06-25")
        ]

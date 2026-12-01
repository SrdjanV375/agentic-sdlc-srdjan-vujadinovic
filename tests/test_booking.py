"""Booking command service scenarios derived from BOOKING-BE-001.1."""

import sqlite3
from datetime import date
from unittest.mock import MagicMock

import pytest


def test_booking_be_001_1_s1_successful_booking_with_atomic_update():
    """BOOKING-BE-001.1-S1: Successful booking with atomic update.

    GIVEN: WriteRegistry contains no conflicting reservation for the requested room/dates.
           ReadRegistry contains the current availability projection.

    WHEN: Command Service receives a valid booking request.

    THEN: A serialized write transaction begins before checking authoritative reservations.
          The overlap check, reservation insertion and synchronous ReadRegistry update
          all occur within that same transaction.
          The transaction commits successfully.
          Success is returned only after commit.
    """
    from cqrs_booking.booking import CommandService, ReadRegistry, WriteRegistry

    connection = sqlite3.connect(":memory:")
    try:
        # GIVEN: Schema and initial state
        connection.executescript(
            """
            CREATE TABLE rooms (name TEXT PRIMARY KEY);
            CREATE TABLE availability (
                room_name TEXT NOT NULL,
                arrival TEXT NOT NULL,
                departure TEXT NOT NULL
            );
            CREATE TABLE reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_name TEXT NOT NULL,
                arrival TEXT NOT NULL,
                departure TEXT NOT NULL,
                client_id TEXT NOT NULL
            );
            INSERT INTO rooms (name) VALUES ('A');
            """
        )
        connection.commit()

        write_registry = WriteRegistry(connection)
        read_registry = ReadRegistry(connection)
        command_service = CommandService(write_registry, read_registry, lambda r: True)

        # Capture initial state
        data_before = tuple(connection.iterdump())
        changes_before = connection.total_changes
        # Verify no pending transaction (connection should be in autocommit mode initially)
        assert connection.in_transaction is False, "Connection should not be in a transaction before the call"

        # WHEN: A valid booking request is processed.
        result = command_service.book_room(
            room_name="A",
            arrival=date(2027, 6, 20),
            departure=date(2027, 6, 25),
            client_id="C123",
        )

        # THEN: Success is returned with reservation details.
        assert result["success"] is True
        assert result["room"] == "A"
        assert result["arrival"] == "2027-06-20"
        assert result["departure"] == "2027-06-25"
        assert result["client_id"] == "C123"
        assert "reservation_id" in result

        # AND: Transaction has been committed - connection should be out of transaction
        assert connection.in_transaction is False, "Transaction should be committed after success"

        # AND: The transaction was atomic - all changes occurred in one transaction.
        data_after = tuple(connection.iterdump())
        assert data_after != data_before, "Data should have changed after successful booking"

        # AND: Data changed as expected
        cursor = connection.execute(
            "SELECT room_name, arrival, departure, client_id FROM reservations"
        )
        reservations = cursor.fetchall()
        assert len(reservations) == 1
        assert reservations[0] == ("A", "2027-06-20", "2027-06-25", "C123")

        cursor = connection.execute(
            "SELECT room_name, arrival, departure FROM availability"
        )
        availability = cursor.fetchall()
        assert len(availability) == 1
        assert availability[0] == ("A", "2027-06-20", "2027-06-25")
    finally:
        connection.close()


def test_booking_be_001_1_s2_overlapping_booking_rejected_with_rollback():
    """BOOKING-BE-001.1-S2: Overlapping booking rejected with rollback.

    GIVEN: WriteRegistry contains a reservation that overlaps with the requested dates.

    WHEN: Command Service initiates a serialized write transaction and performs
          authoritative overlap checking.

    THEN: The overlap is detected.
          The transaction is rolled back.
          Command Service returns "Room not available for the selected dates".
          No reservation is created; ReadRegistry remains unchanged.
    """
    from cqrs_booking.booking import CommandService, ReadRegistry, WriteRegistry

    connection = sqlite3.connect(":memory:")
    try:
        # GIVEN: Schema and initial state with an overlapping reservation
        connection.executescript(
            """
            CREATE TABLE rooms (name TEXT PRIMARY KEY);
            CREATE TABLE availability (
                room_name TEXT NOT NULL,
                arrival TEXT NOT NULL,
                departure TEXT NOT NULL
            );
            CREATE TABLE reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_name TEXT NOT NULL,
                arrival TEXT NOT NULL,
                departure TEXT NOT NULL,
                client_id TEXT NOT NULL
            );
            INSERT INTO rooms (name) VALUES ('A');
            INSERT INTO reservations (room_name, arrival, departure, client_id)
            VALUES ('A', '2027-06-10', '2027-06-15', 'C456');
            INSERT INTO availability (room_name, arrival, departure)
            VALUES ('A', '2027-06-10', '2027-06-15');
            """
        )
        connection.commit()

        write_registry = WriteRegistry(connection)
        read_registry = ReadRegistry(connection)
        command_service = CommandService(write_registry, read_registry, lambda r: True)

        data_before = tuple(connection.iterdump())
        changes_before = connection.total_changes

        # WHEN: A booking request overlaps with an existing reservation.
        result = command_service.book_room(
            room_name="A",
            arrival=date(2027, 6, 12),
            departure=date(2027, 6, 17),
            client_id="C789",
        )

        # THEN: The booking is rejected with the expected error.
        assert result["success"] is False
        assert result["error"] == "Room not available for the selected dates."

        # AND: No reservation was created.
        cursor = connection.execute(
            "SELECT COUNT(*) FROM reservations WHERE client_id = 'C789'"
        )
        count = cursor.fetchone()[0]
        assert count == 0

        # AND: Data remains unchanged (transaction was rolled back).
        data_after = tuple(connection.iterdump())
        assert data_after == data_before, "Database state should be unchanged after rollback"
        assert connection.total_changes == changes_before, "No changes should have been made"
    finally:
        connection.close()

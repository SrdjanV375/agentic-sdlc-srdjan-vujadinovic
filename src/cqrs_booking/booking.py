"""Command service for booking operations."""

import logging
import sqlite3
from datetime import date

from cqrs_booking.availability import ReadRegistry

_logger = logging.getLogger("cqrs_booking.booking")


class ValidationError(Exception):
    """Raised when input validation fails."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class OverlapError(Exception):
    """Raised when a booking overlaps with an existing reservation."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class WriteRegistry:
    """Store reservations in SQLite with overlap checking."""

    def __init__(
        self, connection: sqlite3.Connection, read_registry: ReadRegistry | None = None
    ):
        self.connection = connection
        self.read_registry = read_registry or ReadRegistry(connection)

    def begin_transaction(self) -> None:
        """Serialize overlap checking and both writes."""
        self.connection.isolation_level = None
        self.connection.execute("BEGIN EXCLUSIVE")

    def commit(self) -> None:
        self.connection.execute("COMMIT")

    def rollback(self) -> None:
        if self.connection.in_transaction:
            self.connection.execute("ROLLBACK")

    def check_overlap(self, room_name: str, arrival: date, departure: date) -> bool:
        """Check if the requested dates overlap with any existing reservation."""
        rows = self.connection.execute(
            """
            SELECT 1
            FROM reservations
            WHERE room_name = ?
              AND arrival < ?
              AND departure > ?
            LIMIT 1
            """,
            (room_name, departure.isoformat(), arrival.isoformat()),
        )
        return rows.fetchone() is not None

    def insert_reservation(
        self,
        room_name: str,
        arrival: date,
        departure: date,
        client_id: str,
    ) -> int:
        """Insert a reservation and return its ID."""
        cursor = self.connection.execute(
            """
            INSERT INTO reservations (room_name, arrival, departure, client_id)
            VALUES (?, ?, ?, ?)
            RETURNING id
            """,
            (room_name, arrival.isoformat(), departure.isoformat(), client_id),
        )
        return cursor.fetchone()[0]

    def insert_availability_projection(
        self,
        room_name: str,
        arrival: date,
        departure: date,
    ) -> None:
        """Synchronously notify the read registry without committing either write."""
        self.read_registry.record_reservation(room_name, arrival, departure)

    def remove_availability_projection(
        self,
        room_name: str,
        arrival: date,
        departure: date,
    ) -> None:
        """Remove from availability projection when canceling."""
        self.connection.execute(
            """
            DELETE FROM availability
            WHERE room_name = ? AND arrival = ? AND departure = ?
            """,
            (room_name, arrival.isoformat(), departure.isoformat()),
        )


class CommandService:
    """Process booking commands with validation and overlap checking."""

    def __init__(
        self,
        write_registry: WriteRegistry,
        read_registry: ReadRegistry,
        room_exists_func,
    ):
        self.write_registry = write_registry
        if write_registry.connection is not read_registry.connection:
            raise ValueError(
                "Booking registries must share one transaction connection."
            )
        self.write_registry.read_registry = read_registry
        self.room_exists_func = room_exists_func

    def book_room(
        self,
        room_name: str,
        arrival,
        departure,
        client_id: str,
    ) -> dict:
        """Process a booking request.

        Returns a dict with 'success' boolean and optional 'error' message.
        """
        # Validate inputs
        if not room_name or not room_name.strip():
            return {"success": False, "error": "Room name is required."}
        if not client_id or not client_id.strip():
            return {"success": False, "error": "Client identifier is required."}

        # Parse and validate dates
        if arrival is None:
            return {"success": False, "error": "Arrival date is required."}
        if departure is None:
            return {"success": False, "error": "Departure date is required."}
        if isinstance(arrival, str):
            try:
                arrival = date.fromisoformat(arrival)
            except ValueError:
                return {"success": False, "error": "Invalid arrival date format."}
        if isinstance(departure, str):
            try:
                departure = date.fromisoformat(departure)
            except ValueError:
                return {"success": False, "error": "Invalid departure date format."}

        if not isinstance(arrival, date):
            return {"success": False, "error": "Invalid arrival date format."}
        if not isinstance(departure, date):
            return {"success": False, "error": "Invalid departure date format."}
        if arrival >= departure:
            return {"success": False, "error": "Arrival must be before departure."}

        # Check for overlaps in a transaction
        self.connection = self.write_registry.connection
        try:
            # Lookup failures are technical errors, not unknown-room feedback.
            if not self.room_exists_func(room_name):
                return {"success": False, "error": "Room not found."}
            # Start transaction
            self.write_registry.begin_transaction()

            # Check overlap
            if self.write_registry.check_overlap(room_name, arrival, departure):
                self.write_registry.rollback()
                # Log overlap failure (exclude dates, client_id, other sensitive data)
                _logger.error("booking failure")
                return {
                    "success": False,
                    "error": "Room not available for the selected dates.",
                }

            # Insert reservation
            reservation_id = self.write_registry.insert_reservation(
                room_name, arrival, departure, client_id
            )

            # Update availability projection (synchronous)
            self.write_registry.insert_availability_projection(
                room_name, arrival, departure
            )

            # Commit
            self.write_registry.commit()

            return {
                "success": True,
                "reservation_id": reservation_id,
                "room": room_name,
                "arrival": arrival.isoformat(),
                "departure": departure.isoformat(),
                "client_id": client_id,
            }
        except Exception:
            try:
                self.write_registry.rollback()
            except sqlite3.Error:
                # The request owner closes a broken connection; expose no internals.
                _logger.error("booking rollback failure", exc_info=False)
            return {"success": False, "error": "Booking failed. Please try again."}


def _room_exists(connection: sqlite3.Connection, room_name: str) -> bool:
    """Check if a room exists in the database."""
    row = connection.execute(
        "SELECT 1 FROM rooms WHERE name = ?", (room_name,)
    ).fetchone()
    return row is not None


def create_command_service(connection: sqlite3.Connection) -> CommandService:
    """Create a command service wired to the database connection."""
    read_registry = ReadRegistry(connection)
    write_registry = WriteRegistry(connection, read_registry)
    return CommandService(
        write_registry=write_registry,
        read_registry=read_registry,
        room_exists_func=lambda r: _room_exists(connection, r),
    )

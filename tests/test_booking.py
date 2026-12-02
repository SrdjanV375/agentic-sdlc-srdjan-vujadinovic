"""Booking command service scenarios derived from BOOKING-BE-001.1."""

import sqlite3
from datetime import date


def test_booking_be_001_1_s1_successful_booking_with_atomic_update():
    """BOOKING-BE-001.1-S1: Successful booking with atomic update.

    GIVEN: WriteRegistry has no conflicting reservation for the requested stay.
           ReadRegistry contains the current availability projection.

    WHEN: Command Service receives a valid booking request.

    THEN: A serialized write transaction begins before the overlap check.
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
        # GIVEN: No transaction is active before the call.
        assert (
            connection.in_transaction is False
        ), "Connection should not be in a transaction before the call"

        # Capture SQL statements using trace callback
        statements = []
        connection.set_trace_callback(statements.append)

        # WHEN: A valid booking request is processed.
        result = command_service.book_room(
            room_name="A",
            arrival=date(2027, 6, 20),
            departure=date(2027, 6, 25),
            client_id="C123",
        )

        # END: Stop capturing statements
        connection.set_trace_callback(None)

        # THEN: Success is returned with reservation details.
        assert result["success"] is True
        assert result["room"] == "A"
        assert result["arrival"] == "2027-06-20"
        assert result["departure"] == "2027-06-25"
        assert result["client_id"] == "C123"
        assert "reservation_id" in result

        # AND: Transaction has been committed - connection should be out of transaction
        assert (
            connection.in_transaction is False
        ), "Transaction should be committed after success"

        # AND: Normalize captured statements (case and whitespace)
        def normalize(stmt: str) -> str:
            return " ".join(stmt.strip().upper().split())

        normalized = [normalize(s) for s in statements if s.strip()]

        # AND: Assert statement order and counts
        # 1. BEGIN IMMEDIATE or BEGIN EXCLUSIVE
        begin_statements = [s for s in normalized if s.startswith("BEGIN")]
        assert (
            len(begin_statements) == 1
        ), f"Expected one BEGIN, got: {begin_statements}"
        assert (
            "EXCLUSIVE" in begin_statements[0]
        ), f"Expected BEGIN EXCLUSIVE, got {begin_statements[0]}"

        # 2. The authoritative overlap SELECT from reservations
        select_statements = [s for s in normalized if s.startswith("SELECT")]
        assert (
            len(select_statements) >= 1
        ), f"Expected at least one SELECT, got {len(select_statements)}"
        overlap_select = [s for s in select_statements if "RESERVATIONS" in s]
        assert (
            len(overlap_select) == 1
        ), f"Expected exactly one reservations SELECT, got {overlap_select}"

        # 3. INSERT into reservations
        insert_reservations = [
            s for s in normalized if s.startswith("INSERT INTO RESERVATIONS")
        ]
        assert (
            len(insert_reservations) == 1
        ), f"Expected exactly one reservations INSERT, got {len(insert_reservations)}"

        # 4. INSERT into availability
        insert_availability = [
            s for s in normalized if s.startswith("INSERT INTO AVAILABILITY")
        ]
        assert (
            len(insert_availability) == 1
        ), f"Expected exactly one availability INSERT, got {len(insert_availability)}"

        # 5. COMMIT
        commit_statements = [s for s in normalized if s.startswith("COMMIT")]
        assert (
            len(commit_statements) == 1
        ), f"Expected exactly one COMMIT, got {len(commit_statements)}"

        # THEN: SQL operations occur in the required transaction order.
        assert (
            normalized.index(begin_statements[0])
            < normalized.index(overlap_select[0])
            < normalized.index(insert_reservations[0])
            < normalized.index(insert_availability[0])
            < normalized.index(commit_statements[0])
        )

        # AND: No ROLLBACK
        rollback_statements = [s for s in normalized if s.startswith("ROLLBACK")]
        assert (
            len(rollback_statements) == 0
        ), f"Expected no ROLLBACK, got {rollback_statements}"

        # AND: The transaction was atomic - all changes occurred in one transaction.
        data_after = tuple(connection.iterdump())
        assert (
            data_after != data_before
        ), "Data should have changed after successful booking"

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

        # Capture initial state
        data_before = tuple(connection.iterdump())
        changes_before = connection.total_changes
        # GIVEN: No transaction is active before the call.
        assert (
            connection.in_transaction is False
        ), "Connection should not be in a transaction before the call"

        # Capture SQL statements using trace callback
        statements = []
        connection.set_trace_callback(statements.append)

        # WHEN: A booking request overlaps with an existing reservation.
        result = command_service.book_room(
            room_name="A",
            arrival=date(2027, 6, 12),
            departure=date(2027, 6, 17),
            client_id="C789",
        )

        # END: Stop capturing statements
        connection.set_trace_callback(None)

        # THEN: The booking is rejected with the expected error.
        assert result["success"] is False
        assert result["error"] == "Room not available for the selected dates."

        # AND: No transaction remains active after rollback.
        assert (
            connection.in_transaction is False
        ), "Transaction should be rolled back after rejection"

        # AND: Normalize captured statements (case and whitespace)
        def normalize(stmt: str) -> str:
            return " ".join(stmt.strip().upper().split())

        normalized = [normalize(s) for s in statements if s.strip()]

        # AND: Assert statement order and counts
        # 1. BEGIN IMMEDIATE or BEGIN EXCLUSIVE
        begin_statements = [s for s in normalized if s.startswith("BEGIN")]
        assert (
            len(begin_statements) == 1
        ), f"Expected one BEGIN, got: {begin_statements}"
        assert (
            "EXCLUSIVE" in begin_statements[0]
        ), f"Expected BEGIN EXCLUSIVE, got {begin_statements[0]}"

        # 2. The authoritative overlap SELECT from reservations
        select_statements = [s for s in normalized if s.startswith("SELECT")]
        assert (
            len(select_statements) >= 1
        ), f"Expected at least one SELECT, got {len(select_statements)}"
        overlap_select = [s for s in select_statements if "RESERVATIONS" in s]
        assert (
            len(overlap_select) == 1
        ), f"Expected exactly one reservations SELECT, got {overlap_select}"

        # 3. ROLLBACK
        rollback_statements = [s for s in normalized if s.startswith("ROLLBACK")]
        assert (
            len(rollback_statements) == 1
        ), f"Expected exactly one ROLLBACK, got {rollback_statements}"

        # THEN: SQL operations occur in the required transaction order.
        assert (
            normalized.index(begin_statements[0])
            < normalized.index(overlap_select[0])
            < normalized.index(rollback_statements[0])
        )

        # AND: No COMMIT
        commit_statements = [s for s in normalized if s.startswith("COMMIT")]
        assert (
            len(commit_statements) == 0
        ), f"Expected no COMMIT, got {commit_statements}"

        # AND: No reservation/projection INSERT
        insert_statements = [s for s in normalized if s.startswith("INSERT")]
        assert (
            len(insert_statements) == 0
        ), f"Expected no INSERT, got {insert_statements}"

        # AND: No reservation was created.
        cursor = connection.execute(
            "SELECT COUNT(*) FROM reservations WHERE client_id = 'C789'"
        )
        count = cursor.fetchone()[0]
        assert count == 0

        # AND: Data remains unchanged (transaction was rolled back).
        data_after = tuple(connection.iterdump())
        assert (
            data_after == data_before
        ), "Database state should be unchanged after rollback"
        assert (
            connection.total_changes == changes_before
        ), "No changes should have been made"
    finally:
        connection.close()


def test_booking_be_001_1_s3_read_projection_update_failure_triggers_rollback(
    monkeypatch,
):
    """BOOKING-BE-001.1-S3: Read-projection update failure triggers rollback.

    GIVEN: WriteRegistry is configured to fail on ReadRegistry update step.
           WriteRegistry has no conflicting reservation for requested room/dates.
           ReadRegistry is available but will fail during update.

    WHEN: Command Service receives a valid booking request.

    THEN: The transaction is rolled back.
          No reservation is created in WriteRegistry.
          ReadRegistry remains unchanged.
          Command Service returns a generic failure (no success confirmation).
    """
    from cqrs_booking.booking import CommandService, ReadRegistry, WriteRegistry

    connection = sqlite3.connect(":memory:")
    try:
        # GIVEN: Schema and initial state with no conflicting reservation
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
        # GIVEN: No transaction is active before the call.
        assert (
            connection.in_transaction is False
        ), "Connection should not be in a transaction before the call"

        # Capture SQL statements using trace callback
        statements = []
        connection.set_trace_callback(statements.append)

        # WHEN: Configure WriteRegistry to fail during availability projection update
        def failing_projection(room_name, arrival, departure):
            raise RuntimeError("Simulated projection failure")

        monkeypatch.setattr(
            write_registry,
            "insert_availability_projection",
            failing_projection,
        )

        # WHEN: A valid booking request is processed but fails during projection update
        result = command_service.book_room(
            room_name="A",
            arrival=date(2027, 6, 20),
            departure=date(2027, 6, 25),
            client_id="C123",
        )

        # END: Stop capturing statements
        connection.set_trace_callback(None)

        # THEN: The booking fails with a generic error
        assert result["success"] is False
        assert result["error"] == "Booking failed. Please try again."

        # AND: No transaction remains active after rollback.
        assert (
            connection.in_transaction is False
        ), "Transaction should be rolled back after failure"

        # AND: Normalize captured statements (case and whitespace)
        def normalize(stmt: str) -> str:
            return " ".join(stmt.strip().upper().split())

        normalized = [normalize(s) for s in statements if s.strip()]

        # AND: Assert transaction began
        begin_statements = [s for s in normalized if s.startswith("BEGIN")]
        assert (
            len(begin_statements) == 1
        ), f"Expected one BEGIN, got: {begin_statements}"
        assert (
            "EXCLUSIVE" in begin_statements[0]
        ), f"Expected BEGIN EXCLUSIVE, got {begin_statements[0]}"

        # AND: The authoritative overlap SELECT from reservations
        select_statements = [s for s in normalized if s.startswith("SELECT")]
        assert (
            len(select_statements) >= 1
        ), f"Expected at least one SELECT, got {len(select_statements)}"
        overlap_select = [s for s in select_statements if "RESERVATIONS" in s]
        assert (
            len(overlap_select) == 1
        ), f"Expected exactly one reservations SELECT, got {overlap_select}"

        # AND: INSERT into reservations occurred (before the failure)
        insert_reservations = [
            s for s in normalized if s.startswith("INSERT INTO RESERVATIONS")
        ]
        assert (
            len(insert_reservations) == 1
        ), f"Expected exactly one reservations INSERT, got {len(insert_reservations)}"

        # AND: ROLLBACK occurred
        rollback_statements = [s for s in normalized if s.startswith("ROLLBACK")]
        assert (
            len(rollback_statements) == 1
        ), f"Expected exactly one ROLLBACK, got {rollback_statements}"

        # THEN: SQL operations occur in the required transaction order.
        assert (
            normalized.index(begin_statements[0])
            < normalized.index(overlap_select[0])
            < normalized.index(insert_reservations[0])
            < normalized.index(rollback_statements[0])
        )

        # AND: No COMMIT
        commit_statements = [s for s in normalized if s.startswith("COMMIT")]
        assert (
            len(commit_statements) == 0
        ), f"Expected no COMMIT, got {commit_statements}"

        # AND: No reservation was created (rolled back).
        cursor = connection.execute(
            "SELECT COUNT(*) FROM reservations WHERE client_id = 'C123'"
        )
        count = cursor.fetchone()[0]
        assert count == 0, f"Expected 0 reservations, got {count}"

        # AND: No availability projection entry was created (rolled back).
        cursor = connection.execute(
            "SELECT COUNT(*) FROM availability WHERE room_name = 'A'"
        )
        count = cursor.fetchone()[0]
        assert count == 0, f"Expected 0 availability entries, got {count}"

        # AND: Data remains unchanged (transaction was rolled back).
        data_after = tuple(connection.iterdump())
        assert (
            data_after == data_before
        ), "Database state should be unchanged after rollback"
    finally:
        connection.close()


def test_booking_be_001_1_s4_invalid_dates_rejected_before_transaction():
    """BOOKING-BE-001.1-S4: Invalid dates rejected before transaction starts.

    GIVEN: Command Service receives a request with invalid dates.

    WHEN: Input validation is performed.

    THEN: Validation rejects the request before any transaction is started.
          No reservation or projection data is changed.
          The caller receives a validation result suitable for HTML feedback.
    """
    from cqrs_booking.booking import CommandService, ReadRegistry, WriteRegistry

    connection = sqlite3.connect(":memory:")
    try:
        # GIVEN: Schema and initial state with a valid room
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
        # GIVEN: No transaction is active before the call.
        assert (
            connection.in_transaction is False
        ), "Connection should not be in a transaction before the call"

        # Capture SQL statements using trace callback
        statements = []
        connection.set_trace_callback(statements.append)

        # WHEN: Arrival is after departure (invalid dates).
        result = command_service.book_room(
            room_name="A",
            arrival=date(2027, 6, 15),
            departure=date(2027, 6, 12),
            client_id="C123",
        )

        # END: Stop capturing statements
        connection.set_trace_callback(None)

        # THEN: Validation rejects with an informative message.
        assert result["success"] is False
        assert result["error"] == "Arrival must be before departure."

        # AND: No transaction remains active.
        assert (
            connection.in_transaction is False
        ), "Transaction should not be active before validation"

        # AND: Normalize captured statements (case and whitespace)
        def normalize(stmt: str) -> str:
            return " ".join(stmt.strip().upper().split())

        normalized = [normalize(s) for s in statements if s.strip()]

        # AND: No BEGIN, COMMIT, or ROLLBACK occurred.
        transaction_statements = [
            s
            for s in normalized
            if s.startswith("BEGIN")
            or s.startswith("COMMIT")
            or s.startswith("ROLLBACK")
        ]
        assert (
            len(transaction_statements) == 0
        ), f"Expected no transaction statements, got {transaction_statements}"

        # AND: No INSERT statements occurred.
        insert_statements = [s for s in normalized if s.startswith("INSERT")]
        assert (
            len(insert_statements) == 0
        ), f"Expected no INSERT statements, got {insert_statements}"

        # AND: Data remains unchanged.
        data_after = tuple(connection.iterdump())
        assert (
            data_after == data_before
        ), "Database state should be unchanged after validation failure"
    finally:
        connection.close()


def test_booking_be_001_1_s4_unknown_room_rejected_before_transaction():
    """BOOKING-BE-001.1-S4: Unknown room rejected before transaction starts.

    GIVEN: Command Service receives a request for a room that does not exist.
           Room A exists; the requested room UNKNOWN does not.
           Dates and client identifier are valid.

    WHEN: Input validation checks room existence using the real database-backed
          room-existence check.

    THEN: Validation rejects the request before any transaction is started.
          No reservation or projection data is changed.
          The caller receives "Room not found." suitable for HTML feedback.
    """
    from cqrs_booking.booking import CommandService, ReadRegistry, WriteRegistry

    connection = sqlite3.connect(":memory:")
    try:
        # GIVEN: Schema and initial state with only room A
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
        command_service = CommandService(
            write_registry,
            read_registry,
            lambda r: connection.execute(
                "SELECT 1 FROM rooms WHERE name = ?", (r,)
            ).fetchone()
            is not None,
        )

        # Capture initial state
        data_before = tuple(connection.iterdump())
        # GIVEN: No transaction is active before the call.
        assert (
            connection.in_transaction is False
        ), "Connection should not be in a transaction before the call"

        # Capture SQL statements using trace callback
        statements = []
        connection.set_trace_callback(statements.append)

        # WHEN: Request for unknown room with valid dates and client_id.
        result = command_service.book_room(
            room_name="UNKNOWN",
            arrival=date(2027, 6, 20),
            departure=date(2027, 6, 25),
            client_id="C123",
        )

        # END: Stop capturing statements
        connection.set_trace_callback(None)

        # THEN: Validation rejects with "Room not found."
        assert result["success"] is False
        assert result["error"] == "Room not found."

        # AND: No transaction remains active.
        assert (
            connection.in_transaction is False
        ), "Transaction should not be active before validation"

        # AND: Normalize captured statements (case and whitespace)
        def normalize(stmt: str) -> str:
            return " ".join(stmt.strip().upper().split())

        normalized = [normalize(s) for s in statements if s.strip()]

        # AND: No BEGIN, COMMIT, ROLLBACK, INSERT, UPDATE, or DELETE occurred.
        sql_statements = [
            s
            for s in normalized
            if s.startswith("BEGIN")
            or s.startswith("COMMIT")
            or s.startswith("ROLLBACK")
            or s.startswith("INSERT")
            or s.startswith("UPDATE")
            or s.startswith("DELETE")
        ]
        assert (
            len(sql_statements) == 0
        ), f"Expected no transactional SQL, got {sql_statements}"

        # AND: Data remains unchanged.
        data_after = tuple(connection.iterdump())
        assert (
            data_after == data_before
        ), "Database state should be unchanged after validation failure"

        # AND: No reservation was created.
        cursor = connection.execute(
            "SELECT COUNT(*) FROM reservations WHERE client_id = 'C123'"
        )
        count = cursor.fetchone()[0]
        assert count == 0, f"Expected 0 reservations, got {count}"

        # AND: No availability projection entry was created.
        cursor = connection.execute(
            "SELECT COUNT(*) FROM availability WHERE room_name = 'UNKNOWN'"
        )
        count = cursor.fetchone()[0]
        assert count == 0, f"Expected 0 availability entries, got {count}"
    finally:
        connection.close()


def test_booking_be_001_1_s5_empty_client_identifier_rejected_before_transaction():
    """BOOKING-BE-001.1-S5: Empty client identifier rejected before transaction.

    GIVEN: Command Service receives a request with an empty client identifier.
           Room A exists; dates are valid.

    WHEN: Input validation is performed.

    THEN: Validation rejects the request before any transaction is started.
          No reservation or projection data is changed.
          The caller receives "Client identifier is required." suitable for
          HTML feedback.
    """
    from cqrs_booking.booking import CommandService, ReadRegistry, WriteRegistry

    connection = sqlite3.connect(":memory:")
    try:
        # GIVEN: Schema and initial state with a valid room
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
        command_service = CommandService(
            write_registry,
            read_registry,
            lambda r: connection.execute(
                "SELECT 1 FROM rooms WHERE name = ?", (r,)
            ).fetchone()
            is not None,
        )

        # Capture initial state
        data_before = tuple(connection.iterdump())
        # GIVEN: No transaction is active before the call.
        assert (
            connection.in_transaction is False
        ), "Connection should not be in a transaction before the call"

        # Capture SQL statements using trace callback
        statements = []
        connection.set_trace_callback(statements.append)

        # WHEN: Empty client identifier with valid room and dates.
        result = command_service.book_room(
            room_name="A",
            arrival=date(2027, 6, 20),
            departure=date(2027, 6, 25),
            client_id="",
        )

        # END: Stop capturing statements
        connection.set_trace_callback(None)

        # THEN: Validation rejects with "Client identifier is required."
        assert result["success"] is False
        assert result["error"] == "Client identifier is required."

        # AND: No transaction remains active.
        assert (
            connection.in_transaction is False
        ), "Transaction should not be active before validation"

        # AND: Normalize captured statements (case and whitespace)
        def normalize(stmt: str) -> str:
            return " ".join(stmt.strip().upper().split())

        normalized = [normalize(s) for s in statements if s.strip()]

        # AND: No BEGIN, COMMIT, ROLLBACK, INSERT, UPDATE, or DELETE occurred.
        sql_statements = [
            s
            for s in normalized
            if s.startswith("BEGIN")
            or s.startswith("COMMIT")
            or s.startswith("ROLLBACK")
            or s.startswith("INSERT")
            or s.startswith("UPDATE")
            or s.startswith("DELETE")
        ]
        assert (
            len(sql_statements) == 0
        ), f"Expected no transactional SQL, got {sql_statements}"

        # AND: Data remains unchanged.
        data_after = tuple(connection.iterdump())
        assert (
            data_after == data_before
        ), "Database state should be unchanged after validation failure"

        # AND: No reservation was created.
        cursor = connection.execute(
            "SELECT COUNT(*) FROM reservations WHERE client_id = ''"
        )
        count = cursor.fetchone()[0]
        assert count == 0, f"Expected 0 reservations, got {count}"
    finally:
        connection.close()


def test_booking_fe_001_1_s1_valid_booking_submission():
    """BOOKING-FE-001.1-S1: Valid booking submission returns confirmation.

    GIVEN: The booking form is displayed.
           All inputs (room, arrival, departure, client_identifier) are valid.
           Room A exists; dates are valid.

    WHEN: The user submits the booking form via POST to /book.

    THEN: A booking confirmation page is displayed with the expected details.
    """
    import tempfile

    from cqrs_booking.app import create_app_from_env

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    import os

    original_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = tmp_path

    try:
        app = create_app_from_env()
        client = app.test_client()

        # Seed room A before testing
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("A",))
        conn.commit()
        conn.close()

        # WHEN: GET /booking returns the booking form.
        response = client.get("/booking")

        # THEN: Form is present with all required inputs.
        assert response.status_code == 200
        body = response.data.decode()
        assert '<form method="post" action="/book">' in body
        assert 'name="room"' in body
        assert 'name="arrival"' in body
        assert 'name="departure"' in body
        assert 'name="client_identifier"' in body

        # WHEN: Valid booking data is submitted.
        booking_response = client.post(
            "/book",
            data={
                "room": "A",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "C123",
            },
        )

        # THEN: Booking confirmation page is displayed with expected details.
        assert booking_response.status_code == 200
        confirm_body = booking_response.data.decode()
        assert "Booking Confirmed" in confirm_body
        assert "<li>Room: A</li>" in confirm_body
        assert "<li>Arrival: 2027-06-20</li>" in confirm_body
        assert "<li>Departure: 2027-06-25</li>" in confirm_body
        assert "<li>Client ID: C123</li>" in confirm_body
        assert '<a href="/booking">Make another booking</a>' in confirm_body
    finally:
        if original_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = original_path
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def test_booking_fe_001_1_s2_invalid_dates_show_error_no_booking():
    """BOOKING-FE-001.1-S2: Invalid dates show error, no booking created.

    GIVEN: The booking form is accessible.
           Room A exists and the client identifier is valid.
           Capture reservation and availability data before submission.

    WHEN: Submit POST /book with arrival 2027-06-17 and departure 2027-06-15
          (arrival is after departure).

    THEN: The HTML response explains that arrival must be before departure.
          No successful booking confirmation is displayed.
          No reservation is created.
          Reservation and availability data remain unchanged.
    """
    import tempfile

    from cqrs_booking.app import create_app_from_env

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    import os

    original_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = tmp_path

    try:
        app = create_app_from_env()
        client = app.test_client()

        # Seed room A before testing
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("A",))
        conn.commit()
        conn.close()

        # Capture initial state
        conn = sqlite3.connect(tmp_path)
        reservations_before = conn.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
        availability_before = conn.execute(
            "SELECT COUNT(*) FROM availability"
        ).fetchone()[0]
        conn.close()

        # WHEN: Invalid dates (arrival after departure) are submitted.
        response = client.post(
            "/book",
            data={
                "room": "A",
                "arrival": "2027-06-17",
                "departure": "2027-06-15",
                "client_identifier": "C123",
            },
        )

        # THEN: Booking fails with error message.
        assert response.status_code == 200
        body = response.data.decode()
        assert "Booking Failed" in body
        assert "Arrival must be before departure" in body
        assert "Booking Confirmed" not in body

        # THEN: No reservation or availability entry was created.
        conn = sqlite3.connect(tmp_path)
        reservations_after = conn.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
        availability_after = conn.execute(
            "SELECT COUNT(*) FROM availability"
        ).fetchone()[0]
        conn.close()

        assert (
            reservations_after == reservations_before
        ), "No reservation should be created"
        assert (
            availability_after == availability_before
        ), "No availability entry should be created"
    finally:
        if original_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = original_path
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def test_booking_fe_001_1_s3_unknown_room_shows_error_no_booking():
    """BOOKING-FE-001.1-S3: Unknown room shows error, no booking created.

    GIVEN: The booking form is accessible.
           Room A exists; requested room UNKNOWN does not.
           Dates and client identifier are valid.

    WHEN: Submit POST /book with unknown room name.

    THEN: HTML explains that the room was not found.
          No booking confirmation is displayed.
          No reservation is created.
          Reservation and availability data remain unchanged.
    """
    import tempfile

    from cqrs_booking.app import create_app_from_env

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    import os

    original_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = tmp_path

    try:
        app = create_app_from_env()
        client = app.test_client()

        # Seed room A before testing
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("A",))
        conn.commit()
        conn.close()

        # Capture initial state
        conn = sqlite3.connect(tmp_path)
        reservations_before = conn.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
        availability_before = conn.execute(
            "SELECT COUNT(*) FROM availability"
        ).fetchone()[0]
        conn.close()

        # WHEN: Request for unknown room with valid dates.
        response = client.post(
            "/book",
            data={
                "room": "UNKNOWN",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "C123",
            },
        )

        # THEN: Booking fails with room not found error.
        assert response.status_code == 200
        body = response.data.decode()
        assert "Booking Failed" in body
        assert "Room not found" in body
        assert "Booking Confirmed" not in body

        # THEN: No reservation or availability entry was created.
        conn = sqlite3.connect(tmp_path)
        reservations_after = conn.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
        availability_after = conn.execute(
            "SELECT COUNT(*) FROM availability"
        ).fetchone()[0]
        conn.close()

        assert (
            reservations_after == reservations_before
        ), "No reservation should be created"
        assert (
            availability_after == availability_before
        ), "No availability entry should be created"
    finally:
        if original_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = original_path
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def test_booking_fe_001_1_s4_empty_client_identifier_shows_error_no_booking():
    """BOOKING-FE-001.1-S4: Empty client identifier shows error, no booking.

    GIVEN: Room A exists and dates are valid.

    WHEN: Submit POST /book with client_identifier="".

    THEN: HTML explains that the client identifier is required.
          No booking confirmation is displayed.
          No reservation is created.
          Reservation and availability data remain unchanged.
    """
    import tempfile

    from cqrs_booking.app import create_app_from_env

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    import os

    original_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = tmp_path

    try:
        app = create_app_from_env()
        client = app.test_client()

        # Seed room A before testing
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("A",))
        conn.commit()
        conn.close()

        # Capture initial state
        conn = sqlite3.connect(tmp_path)
        reservations_before = conn.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
        availability_before = conn.execute(
            "SELECT COUNT(*) FROM availability"
        ).fetchone()[0]
        conn.close()

        # WHEN: Empty client identifier with valid room and dates.
        response = client.post(
            "/book",
            data={
                "room": "A",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "",
            },
        )

        # THEN: Booking fails with client identifier required error.
        assert response.status_code == 200
        body = response.data.decode()
        assert "Booking Failed" in body
        assert "Client identifier is required" in body
        assert "Booking Confirmed" not in body

        # THEN: No reservation or availability entry was created.
        conn = sqlite3.connect(tmp_path)
        reservations_after = conn.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
        availability_after = conn.execute(
            "SELECT COUNT(*) FROM availability"
        ).fetchone()[0]
        conn.close()

        assert (
            reservations_after == reservations_before
        ), "No reservation should be created"
        assert (
            availability_after == availability_before
        ), "No availability entry should be created"
    finally:
        if original_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = original_path
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def test_booking_story_001_s1_successful_booking_workflow():
    """BOOKING-STORY-001-S1: Successful booking workflow end-to-end.

    GIVEN: Room A exists and is available for 2027-06-20 to 2027-06-25.
           Client identifier is C123.

    WHEN: Open the booking form and submit the booking through POST /book.

    THEN: HTML displays booking confirmation.
          The reservations table contains the exact room, client and stay dates.
          The availability projection contains the matching stay.
          A subsequent availability request for overlapping dates excludes room A.
    """
    import tempfile

    from cqrs_booking.app import create_app_from_env

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    import os

    original_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = tmp_path

    try:
        app = create_app_from_env()
        client = app.test_client()

        # Seed room A before testing
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("A",))
        conn.commit()
        conn.close()

        # WHEN: Submit booking for room A, 2027-06-20 to 2027-06-25.
        booking_response = client.post(
            "/book",
            data={
                "room": "A",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "C123",
            },
        )

        # THEN: Booking confirmation is displayed.
        assert booking_response.status_code == 200
        body = booking_response.data.decode()
        assert "Booking Confirmed" in body
        assert "<li>Room: A</li>" in body
        assert "<li>Arrival: 2027-06-20</li>" in body
        assert "<li>Departure: 2027-06-25</li>" in body
        assert "<li>Client ID: C123</li>" in body

        # THEN: Reservations table contains the booking.
        conn = sqlite3.connect(tmp_path)
        cursor = conn.execute(
            "SELECT room_name, arrival, departure, client_id FROM reservations"
        )
        reservations = cursor.fetchall()
        assert len(reservations) == 1
        assert reservations[0] == ("A", "2027-06-20", "2027-06-25", "C123")

        # THEN: Availability projection contains the booking.
        cursor = conn.execute("SELECT room_name, arrival, departure FROM availability")
        availability = cursor.fetchall()
        assert len(availability) == 1
        assert availability[0] == ("A", "2027-06-20", "2027-06-25")

        # THEN: Subsequent availability request for overlapping dates excludes room A.
        conn.close()

        # Search for overlapping dates: 2027-06-21 to 2027-06-23
        availability_response = client.get(
            "/availability",
            query_string={
                "arrival": "2027-06-21",
                "departure": "2027-06-23",
            },
        )

        assert availability_response.status_code == 200
        avail_body = availability_response.data.decode()
        assert (
            "<li>A</li>" not in avail_body
        ), "Room A should not be available for overlapping dates"
        assert "No rooms available" in avail_body or "<ul>" not in avail_body
    finally:
        if original_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = original_path
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def test_booking_story_001_s2_overlapping_booking_rejected():
    """BOOKING-STORY-001-S2: Overlapping booking rejected end-to-end.

    GIVEN: Room A has an existing reservation and matching availability projection
           for 2027-06-10 to 2027-06-15.
           Client C456 submits a booking for A from 2027-06-12 to 2027-06-17.

    WHEN: Submit POST /book with overlapping dates.

    THEN: Response shows "Room not available for the selected dates."
          and no booking confirmation.
          Reservation and projection data remain unchanged.
    """
    import tempfile

    from cqrs_booking.app import create_app_from_env

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    import os

    original_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = tmp_path

    try:
        app = create_app_from_env()
        client = app.test_client()

        # Seed room A and pre-existing reservation
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("A",))
        conn.execute(
            "INSERT INTO reservations "
            "(room_name, arrival, departure, client_id) VALUES (?, ?, ?, ?)",
            ("A", "2027-06-10", "2027-06-15", "C123"),
        )
        conn.execute(
            "INSERT INTO availability(room_name, arrival, departure) VALUES (?, ?, ?)",
            ("A", "2027-06-10", "2027-06-15"),
        )
        conn.commit()

        # Capture initial state
        reservations_before = conn.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
        availability_before = conn.execute(
            "SELECT COUNT(*) FROM availability"
        ).fetchone()[0]
        conn.close()

        # WHEN: Submit booking for overlapping dates.
        booking_response = client.post(
            "/book",
            data={
                "room": "A",
                "arrival": "2027-06-12",
                "departure": "2027-06-17",
                "client_identifier": "C456",
            },
        )

        # THEN: Response shows "Room not available for the selected dates."
        assert booking_response.status_code == 200
        body = booking_response.data.decode()
        assert "Booking Failed" in body
        assert "Room not available for the selected dates" in body
        assert "Booking Confirmed" not in body

        # THEN: Reservation and projection data remain unchanged.
        conn = sqlite3.connect(tmp_path)
        reservations_after = conn.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
        availability_after = conn.execute(
            "SELECT COUNT(*) FROM availability"
        ).fetchone()[0]

        # Verify existing reservation is still there
        cursor = conn.execute(
            "SELECT room_name, arrival, departure, client_id FROM reservations"
        )
        existing = cursor.fetchone()
        assert existing == ("A", "2027-06-10", "2027-06-15", "C123")

        conn.close()

        assert (
            reservations_after == reservations_before
        ), "No new reservation should be created"
        assert (
            availability_after == availability_before
        ), "No new availability entry should be created"
    finally:
        if original_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = original_path
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def test_booking_story_001_s3_booking_on_departure_date():
    """BOOKING-STORY-001-S3: Booking starting on previous departure date.

    GIVEN: Room A is reserved from 2027-06-10 to 2027-06-15 and has no
           other conflicting reservations.
           Client C789 submits a booking for A from 2027-06-15 to 2027-06-18.

    WHEN: Submit POST /book with arrival on previous departure date.

    THEN: A reservation is created for Room A, client C789, 2027-06-15 to 2027-06-18.
          The availability read projection is updated.
          The Web Interface displays a booking confirmation.
    """
    import tempfile

    from cqrs_booking.app import create_app_from_env

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    import os

    original_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = tmp_path

    try:
        app = create_app_from_env()
        client = app.test_client()

        # Seed room A and pre-existing reservation for 2027-06-10 to 2027-06-15
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("A",))
        conn.execute(
            "INSERT INTO reservations "
            "(room_name, arrival, departure, client_id) VALUES (?, ?, ?, ?)",
            ("A", "2027-06-10", "2027-06-15", "C123"),
        )
        conn.execute(
            "INSERT INTO availability(room_name, arrival, departure) VALUES (?, ?, ?)",
            ("A", "2027-06-10", "2027-06-15"),
        )
        conn.commit()

        # Capture initial state
        reservations_before = conn.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
        availability_before = conn.execute(
            "SELECT COUNT(*) FROM availability"
        ).fetchone()[0]
        conn.close()

        # WHEN: Submit booking starting on the previous departure date.
        booking_response = client.post(
            "/book",
            data={
                "room": "A",
                "arrival": "2027-06-15",
                "departure": "2027-06-18",
                "client_identifier": "C789",
            },
        )

        # THEN: Booking confirmation is displayed with correct details.
        assert booking_response.status_code == 200
        body = booking_response.data.decode()
        assert "Booking Confirmed" in body
        assert "<li>Room: A</li>" in body
        assert "<li>Arrival: 2027-06-15</li>" in body
        assert "<li>Departure: 2027-06-18</li>" in body
        assert "<li>Client ID: C789</li>" in body

        # THEN: Verify original reservation unchanged and new reservation created.
        conn = sqlite3.connect(tmp_path)

        # Check original reservation is still there
        cursor = conn.execute(
            "SELECT room_name, arrival, departure, client_id FROM reservations "
            "WHERE client_id = 'C123'"
        )
        original = cursor.fetchone()
        assert original == ("A", "2027-06-10", "2027-06-15", "C123")

        # Check new reservation was created
        cursor = conn.execute(
            "SELECT room_name, arrival, departure, client_id FROM reservations "
            "WHERE client_id = 'C789'"
        )
        new = cursor.fetchone()
        assert new == ("A", "2027-06-15", "2027-06-18", "C789")

        # Verify counts
        reservations_after = conn.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
        availability_after = conn.execute(
            "SELECT COUNT(*) FROM availability"
        ).fetchone()[0]

        conn.close()

        assert (
            reservations_after == reservations_before + 1
        ), "One new reservation should be created"
        assert (
            availability_after == availability_before + 1
        ), "One new availability entry should be created"
    finally:
        if original_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = original_path
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def test_booking_story_001_s4_invalid_dates_rejected_before_transaction():
    """BOOKING-STORY-001-S4: Invalid dates rejected end-to-end.

    GIVEN: Room A exists and client C123 is valid.

    WHEN: Submit arrival 2027-06-15 and departure 2027-06-12 through POST /book.

    THEN: The response shows the expected date-validation error
          and no booking confirmation.
          Complete reservation and availability projection rows before
          and after: both must remain unchanged.
    """
    import tempfile

    from cqrs_booking.app import create_app_from_env

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    import os

    original_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = tmp_path

    try:
        app = create_app_from_env()
        client = app.test_client()

        # Seed room A before testing
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("A",))
        conn.commit()

        # Capture complete state before
        reservations_before = conn.execute(
            "SELECT room_name, arrival, departure, client_id "
            "FROM reservations ORDER BY id"
        ).fetchall()
        availability_before = conn.execute(
            "SELECT room_name, arrival, departure "
            "FROM availability ORDER BY room_name, arrival"
        ).fetchall()
        conn.close()

        # WHEN: Invalid dates (arrival after departure) submitted.
        booking_response = client.post(
            "/book",
            data={
                "room": "A",
                "arrival": "2027-06-15",
                "departure": "2027-06-12",
                "client_identifier": "C123",
            },
        )

        # THEN: Response shows date-validation error.
        assert booking_response.status_code == 200
        body = booking_response.data.decode()
        assert "Booking Failed" in body
        assert "Arrival must be before departure" in body
        assert "Booking Confirmed" not in body

        # THEN: Compare complete reservation and availability rows.
        conn = sqlite3.connect(tmp_path)
        reservations_after = conn.execute(
            "SELECT room_name, arrival, departure, client_id "
            "FROM reservations ORDER BY id"
        ).fetchall()
        availability_after = conn.execute(
            "SELECT room_name, arrival, departure "
            "FROM availability ORDER BY room_name, arrival"
        ).fetchall()
        conn.close()

        assert (
            reservations_after == reservations_before
        ), "Reservations must remain unchanged"
        assert (
            availability_after == availability_before
        ), "Availability must remain unchanged"
    finally:
        if original_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = original_path
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def test_booking_story_001_s5_unknown_room_rejected_before_transaction():
    """BOOKING-STORY-001-S5: Unknown room rejected end-to-end.

    GIVEN: Room A exists; room UNKNOWN does not.
           Client C123 submits POST /book for UNKNOWN with valid dates.

    THEN: HTML shows "Room not found." and no booking confirmation.
          Complete reservation and availability projection rows before
          and after: both must remain unchanged.
    """
    import tempfile

    from cqrs_booking.app import create_app_from_env

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    import os

    original_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = tmp_path

    try:
        app = create_app_from_env()
        client = app.test_client()

        # Seed room A before testing
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("A",))
        conn.commit()

        # Capture complete state before
        reservations_before = conn.execute(
            "SELECT room_name, arrival, departure, client_id "
            "FROM reservations ORDER BY id"
        ).fetchall()
        availability_before = conn.execute(
            "SELECT room_name, arrival, departure "
            "FROM availability ORDER BY room_name, arrival"
        ).fetchall()
        conn.close()

        # WHEN: Request for unknown room with valid dates and client_id.
        booking_response = client.post(
            "/book",
            data={
                "room": "UNKNOWN",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "C123",
            },
        )

        # THEN: Response shows room not found error.
        assert booking_response.status_code == 200
        body = booking_response.data.decode()
        assert "Booking Failed" in body
        assert "Room not found" in body
        assert "Booking Confirmed" not in body

        # THEN: Compare complete reservation and availability rows.
        conn = sqlite3.connect(tmp_path)
        reservations_after = conn.execute(
            "SELECT room_name, arrival, departure, client_id "
            "FROM reservations ORDER BY id"
        ).fetchall()
        availability_after = conn.execute(
            "SELECT room_name, arrival, departure "
            "FROM availability ORDER BY room_name, arrival"
        ).fetchall()
        conn.close()

        assert (
            reservations_after == reservations_before
        ), "Reservations must remain unchanged"
        assert (
            availability_after == availability_before
        ), "Availability must remain unchanged"
    finally:
        if original_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = original_path
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def test_booking_story_001_s6_empty_client_identifier_rejected_before_transaction():
    """BOOKING-STORY-001-S6: Empty client identifier rejected end-to-end.

    GIVEN: Room A exists and booking dates are valid.

    WHEN: Submit POST /book with client_identifier="".

    THEN: HTML shows "Client identifier is required."
          and no booking confirmation.
          Complete reservation and availability projection rows before
          and after: both must remain unchanged.
    """
    import tempfile

    from cqrs_booking.app import create_app_from_env

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    import os

    original_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = tmp_path

    try:
        app = create_app_from_env()
        client = app.test_client()

        # Seed room A before testing
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("A",))
        conn.commit()

        # Capture complete state before
        reservations_before = conn.execute(
            "SELECT room_name, arrival, departure, client_id "
            "FROM reservations ORDER BY id"
        ).fetchall()
        availability_before = conn.execute(
            "SELECT room_name, arrival, departure "
            "FROM availability ORDER BY room_name, arrival"
        ).fetchall()
        conn.close()

        # WHEN: Empty client identifier with valid room and dates.
        booking_response = client.post(
            "/book",
            data={
                "room": "A",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "",
            },
        )

        # THEN: Response shows client identifier required error.
        assert booking_response.status_code == 200
        body = booking_response.data.decode()
        assert "Booking Failed" in body
        assert "Client identifier is required" in body
        assert "Booking Confirmed" not in body

        # THEN: Compare complete reservation and availability rows.
        conn = sqlite3.connect(tmp_path)
        reservations_after = conn.execute(
            "SELECT room_name, arrival, departure, client_id "
            "FROM reservations ORDER BY id"
        ).fetchall()
        availability_after = conn.execute(
            "SELECT room_name, arrival, departure "
            "FROM availability ORDER BY room_name, arrival"
        ).fetchall()
        conn.close()

        assert (
            reservations_after == reservations_before
        ), "Reservations must remain unchanged"
        assert (
            availability_after == availability_before
        ), "Availability must remain unchanged"
    finally:
        if original_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = original_path
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

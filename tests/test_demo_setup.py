"""Verify initial room data for local Docker deployment."""

import os
import sqlite3
import subprocess  # nosec B404 - fixed Python module, no shell input
import sys


def test_infra_story_001_s1_seed_initial_rooms(tmp_path):
    """INFRA-STORY-001-S1: Prepare rooms for a fresh local deployment."""
    # GIVEN: A fresh deployment has no database yet.
    database = tmp_path / "booking.db"
    environment = os.environ.copy()
    environment["DATABASE_PATH"] = str(database)

    # WHEN: The documented initial-data command is executed.
    result = subprocess.run(  # nosec B603
        [sys.executable, "-m", "cqrs_booking.seed"],
        env=environment,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )

    # THEN: It succeeds and creates rooms A and B without reservations.
    assert result.returncode == 0, result.stdout + result.stderr
    assert database.is_file()
    connection = sqlite3.connect(database)
    try:
        assert connection.execute(
            "SELECT name FROM rooms ORDER BY name"
        ).fetchall() == [("A",), ("B",)]
        assert connection.execute("SELECT COUNT(*) FROM reservations").fetchone() == (
            0,
        )
        assert connection.execute("SELECT COUNT(*) FROM availability").fetchone() == (
            0,
        )
    finally:
        connection.close()


def test_infra_story_001_s1_repeated_seed_preserves_data(tmp_path, monkeypatch):
    """INFRA-STORY-001-S1: Repeated setup preserves existing booking data."""
    from cqrs_booking.seed import main

    # GIVEN: Initialized rooms and an existing reservation and projection.
    database = tmp_path / "booking.db"
    monkeypatch.setenv("DATABASE_PATH", str(database))
    main()
    connection = sqlite3.connect(database)
    try:
        connection.execute("INSERT INTO rooms (name) VALUES (?)", ("C",))
        connection.execute(
            "INSERT INTO reservations "
            "(room_name, arrival, departure, client_id) VALUES (?, ?, ?, ?)",
            ("A", "2027-06-20", "2027-06-25", "C123"),
        )
        connection.execute(
            "INSERT INTO availability "
            "(room_name, arrival, departure) VALUES (?, ?, ?)",
            ("A", "2027-06-20", "2027-06-25"),
        )
        connection.commit()
        before = tuple(connection.iterdump())

        # WHEN: Initial room setup runs again.
        main()

        # THEN: All rooms, reservations and projection data remain unchanged.
        assert tuple(connection.iterdump()) == before
    finally:
        connection.close()

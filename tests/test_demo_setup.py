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

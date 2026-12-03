"""Availability infrastructure connection-lifetime regression."""

import sqlite3

import pytest

from cqrs_booking.app import create_app_from_env


def test_availability_infra_001_1_s1_connections_close(tmp_path, monkeypatch):
    """AVAILABILITY-INFRA-001.1-S1: Release startup and request connections."""
    # GIVEN: A real application with observable SQLite connection lifetimes.
    opened = []
    connect = sqlite3.connect

    def tracked_connect(*args, **kwargs):
        connection = connect(*args, **kwargs)
        opened.append(connection)
        return connection

    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "booking.db"))
    monkeypatch.setattr(sqlite3, "connect", tracked_connect)
    app = create_app_from_env()
    try:
        # WHEN: Two availability requests finish, including invalid input.
        client = app.test_client()
        for arrival in ("2027-06-20", "invalid"):
            response = client.get(
                "/availability",
                query_string={"arrival": arrival, "departure": "2027-06-25"},
            )
            assert response.status_code == 200

        # THEN: No startup or request connection is retained by the application.
        assert opened
        for connection in opened:
            with pytest.raises(sqlite3.ProgrammingError, match="closed"):
                connection.execute("SELECT 1")
    finally:
        for connection in opened:
            connection.close()

"""Infrastructure scenarios for BOOKING-INFRA-001.

These tests verify deployment for the booking interface.
BOOKING-INFRA-001.1-S1 requires a Docker daemon and the
``requests`` library; they are skipped automatically when either is absent.
"""

import importlib.util
import json
import logging
import os
import sqlite3
import subprocess  # nosec B404
import sys
import time
import uuid
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Shared skip guard for Docker-dependent tests
# ---------------------------------------------------------------------------

_REQUESTS_AVAILABLE = importlib.util.find_spec("requests") is not None


def _docker_available() -> bool:
    try:
        result = subprocess.run(  # nosec B603 B607
            ["docker", "info"],
            capture_output=True,
            timeout=5,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


_SKIP_DOCKER = not (_REQUESTS_AVAILABLE and _docker_available())
_DOCKER_SKIP_REASON = (
    "Docker daemon or 'requests' library not available" if _SKIP_DOCKER else ""
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_IMAGE = "kata-tests"
_APP_PORT = 15180  # fixed test port — unlikely to collide
_VOLUME_PREFIX = "booking-infra-test"


def _start_app_container(
    volume_name: str,
    host_port: int,
    db_path: str = "/data/test.db",
) -> str:
    """Start the application container; return the container ID."""
    result = subprocess.run(  # nosec B603 B607
        [
            "docker",
            "run",
            "-d",
            "--rm",
            "-p",
            f"{host_port}:5000",
            "-v",
            f"{volume_name}:/data",
            "-e",
            f"DATABASE_PATH={db_path}",
            _IMAGE,
            "python",
            "-m",
            "cqrs_booking",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _stop_container(container_id: str) -> None:
    subprocess.run(  # nosec B603 B607
        ["docker", "stop", container_id],
        capture_output=True,
        timeout=15,
    )


def _wait_for_http(url: str, timeout: int = 15) -> None:
    import requests

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            requests.get(url, timeout=1)
            return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"Application at {url} did not become ready in {timeout}s")


def _remove_volume(volume_name: str) -> None:
    subprocess.run(  # nosec B603 B607
        ["docker", "volume", "rm", "-f", volume_name],
        capture_output=True,
    )


def _seed_data(volume_name: str, room_name: str = "A") -> None:
    """Seed a room into the database on the volume."""
    script = (
        "import sqlite3\n"
        "c = sqlite3.connect('/data/test.db')\n"
        "c.execute('INSERT OR IGNORE INTO rooms(name) VALUES(?)', ('A',))\n"
        "c.commit()\n"
        "c.close()\n"
    )
    subprocess.run(  # nosec B603 B607
        [
            "docker",
            "run",
            "--rm",
            "-v",
            f"{volume_name}:/data",
            _IMAGE,
            "python",
            "-c",
            script,
        ],
        capture_output=True,
        text=True,
        check=True,
    )


def _get_reservation_count(volume_name: str) -> int:
    """Return the number of reservations in the database on the volume."""
    script = (
        "import sqlite3\n"
        "c = sqlite3.connect('/data/test.db')\n"
        "count = c.execute('SELECT COUNT(*) FROM reservations').fetchone()[0]\n"
        "print(count)\n"
        "c.close()\n"
    )
    result = subprocess.run(  # nosec B603 B607
        [
            "docker",
            "run",
            "--rm",
            "-v",
            f"{volume_name}:/data",
            _IMAGE,
            "python",
            "-c",
            script,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return int(result.stdout.strip())


def _get_db_tables(volume_name: str) -> dict:
    """Return rooms, availability, and reservations from the volume."""
    rooms_script = "SELECT name FROM rooms ORDER BY name"
    avail_script = (
        "SELECT room_name,arrival,departure FROM availability "
        "ORDER BY room_name,arrival,departure"
    )
    res_script = (
        "SELECT room_name,arrival,departure,client_id FROM reservations "
        "ORDER BY room_name,arrival,departure"
    )
    script = (
        "import sqlite3, json\n"
        "c = sqlite3.connect('/data/test.db')\n"
        f"rooms = sorted(c.execute('{rooms_script}').fetchall())\n"
        f"avail = sorted(c.execute('{avail_script}').fetchall())\n"
        f"res = sorted(c.execute('{res_script}').fetchall())\n"
        "print(json.dumps({'rooms': rooms, 'availability': avail, "
        "'reservations': res}))\n"
        "c.close()\n"
    )
    result = subprocess.run(  # nosec B603 B607
        [
            "docker",
            "run",
            "--rm",
            "-v",
            f"{volume_name}:/data",
            _IMAGE,
            "python",
            "-c",
            script,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout.strip())


def _room_exists(connection: sqlite3.Connection, room_name: str) -> bool:
    """Check if a room exists in the database."""
    row = connection.execute(
        "SELECT 1 FROM rooms WHERE name = ?", (room_name,)
    ).fetchone()
    return row is not None


# ---------------------------------------------------------------------------
# BOOKING-INFRA-001.1-S1
# ---------------------------------------------------------------------------


@pytest.mark.skipif(_SKIP_DOCKER, reason=_DOCKER_SKIP_REASON)
def test_booking_infra_001_1_s1_reach_the_booking_interface():
    """BOOKING-INFRA-001.1-S1: Container serves the booking form.

    GIVEN: The application image is built and its database is initialized.
           The application port is published on the local host.
           Existing rooms are seeded in the database.

    WHEN: The application container starts and the user navigates to the booking route.

    THEN: An HTTP request returns the HTML booking form successfully.
    """
    import requests

    volume = f"{_VOLUME_PREFIX}-{uuid.uuid4().hex[:8]}"
    base_url = f"http://localhost:{_APP_PORT}"
    container_id = None
    try:
        _remove_volume(volume)
        container_id = _start_app_container(volume, _APP_PORT)
        _wait_for_http(base_url + "/booking")

        response = requests.get(base_url + "/booking", timeout=5)

        assert response.status_code == 200
        assert "<form" in response.text
        assert 'name="arrival"' in response.text
        assert 'name="departure"' in response.text
        assert 'name="room"' in response.text
        assert 'name="client_identifier"' in response.text
    finally:
        if container_id:
            _stop_container(container_id)
        _remove_volume(volume)


# ---------------------------------------------------------------------------
# BOOKING-INFRA-001.1-S2
# ---------------------------------------------------------------------------


@pytest.mark.skipif(_SKIP_DOCKER, reason=_DOCKER_SKIP_REASON)
def test_booking_infra_001_1_s2_booking_via_docker_container():
    """BOOKING-INFRA-001.1-S2: Booking via Docker container.

    GIVEN: The application container is running with the persistent volume mounted.
           A valid room exists in the seeded data.

    WHEN: A booking request is submitted via the web interface.

    THEN: The booking is processed and persisted.
          A booking confirmation is displayed.
    """
    import requests

    volume = f"{_VOLUME_PREFIX}-{uuid.uuid4().hex[:8]}"
    base_url = f"http://localhost:{_APP_PORT}"
    container_id = None
    try:
        _remove_volume(volume)
        container_id = _start_app_container(volume, _APP_PORT)
        _wait_for_http(base_url + "/booking")

        _seed_data(volume, "A")

        response = requests.get(base_url + "/booking", timeout=5)
        assert response.status_code == 200

        booking_response = requests.post(
            base_url + "/book",
            data={
                "room": "A",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "C123",
            },
            timeout=5,
        )

        assert booking_response.status_code == 200
        body = booking_response.text
        assert "Booking Confirmed" in body
        assert "A" in body
        assert "C123" in body
        assert "2027-06-20" in body
        assert "2027-06-25" in body

        reservation_count = _get_reservation_count(volume)
        assert reservation_count == 1

        data = _get_db_tables(volume)
        assert data["rooms"] == [["A"]]
        assert data["reservations"] == [["A", "2027-06-20", "2027-06-25", "C123"]]
        assert data["availability"] == [["A", "2027-06-20", "2027-06-25"]]
    finally:
        if container_id:
            _stop_container(container_id)
        _remove_volume(volume)


# ---------------------------------------------------------------------------
# BOOKING-INFRA-001.2-S1
# ---------------------------------------------------------------------------


@pytest.mark.skipif(_SKIP_DOCKER, reason=_DOCKER_SKIP_REASON)
def test_booking_infra_001_2_s1_reuse_stored_reservations():
    """BOOKING-INFRA-001.2-S1: Reuse stored reservations after container replace.

    GIVEN: The configured SQLite file is on the mounted persistent volume.
           It contains bookings and the availability projection for a known room.

    WHEN: The application container is replaced using the same volume and configuration.

    THEN: The same room shows the same reservation status.
          Previously committed reservations and projection data remain intact.
    """
    import requests

    volume = f"{_VOLUME_PREFIX}-persist-{uuid.uuid4().hex[:8]}"
    base_url = f"http://localhost:{_APP_PORT}"
    container_id = None
    try:
        _remove_volume(volume)

        container_id = _start_app_container(volume, _APP_PORT)
        _wait_for_http(base_url + "/booking")

        _seed_data(volume, "A")

        booking_response = requests.post(
            base_url + "/book",
            data={
                "room": "A",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "C123",
            },
            timeout=5,
        )
        assert booking_response.status_code == 200

        data_before = _get_db_tables(volume)
        assert data_before["rooms"] == [["A"]]
        assert data_before["reservations"] == [
            ["A", "2027-06-20", "2027-06-25", "C123"]
        ]
        assert data_before["availability"] == [["A", "2027-06-20", "2027-06-25"]]

        _stop_container(container_id)
        container_id = None
        time.sleep(1)

        container_id = _start_app_container(volume, _APP_PORT)
        _wait_for_http(base_url + "/booking")

        response = requests.get(
            base_url + "/availability",
            params={"arrival": "2027-06-21", "departure": "2027-06-24"},
            timeout=5,
        )
        assert response.status_code == 200
        assert "<li>A</li>" not in response.text

        data_after = _get_db_tables(volume)

        assert data_after["rooms"] == data_before["rooms"]
        assert data_after["availability"] == data_before["availability"]
        assert data_after["reservations"] == data_before["reservations"]
    finally:
        if container_id:
            _stop_container(container_id)
        _remove_volume(volume)


# ---------------------------------------------------------------------------
# BOOKING-INFRA-001.3-S1
# ---------------------------------------------------------------------------


def test_booking_infra_001_3_s1_successful_booking_logs_safely_no_details(
    monkeypatch,
):
    """BOOKING-INFRA-001.3-S1: Successful booking logs safely.

    GIVEN: Application logging is enabled.
           A valid booking request is processed.

    WHEN: The booking completes successfully.

    THEN: Logs record a timestamp, component, and "success" outcome.
          Logs exclude client identifiers and booking details.
    """
    import re

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "src")
    )

    from cqrs_booking.app import create_app_from_env

    # GIVEN: Application logging is configured with runtime format.
    runtime_format = "%(asctime)s %(name)s %(levelname)s %(message)s"
    timestamp_re = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d+")

    import tempfile

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    monkeypatch.setenv("DATABASE_PATH", tmp_path)

    # Create app using environment with temp database
    app = create_app_from_env()
    client = app.test_client()

    # Capture formatted output from the cqrs_booking logger hierarchy.
    formatted_lines = []

    class _FormattedCapture(logging.Handler):
        def __init__(self):
            super().__init__()
            self.setFormatter(logging.Formatter(runtime_format))

        def emit(self, record):
            formatted_lines.append(self.format(record))

    logger = logging.getLogger("cqrs_booking")
    original_level = logger.level
    handler = _FormattedCapture()
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)

    try:
        # Seed the room before booking with a distinctive name
        conn = sqlite3.connect(tmp_path)
        conn.execute("INSERT INTO rooms(name) VALUES (?)", ("Luxury-Penthouse-777",))
        conn.commit()
        conn.close()

        # WHEN: A valid booking request is processed with distinctive data.
        response = client.post(
            "/book",
            data={
                "room": "Luxury-Penthouse-777",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "Client-X99-Z",
            },
        )

        # THEN: Success response is returned.
        assert response.status_code == 200
        body = response.data.decode()
        assert "Booking Confirmed" in body

        # AND: At least one application log record was emitted.
        assert formatted_lines, "Expected at least one log line from cqrs_booking"

        # AND: Every formatted log line has a timestamp, the component name,
        #      and a success-level keyword — matching the runtime format.
        success_line_found = False
        for line in formatted_lines:
            assert timestamp_re.match(line), f"Log line missing timestamp: {line!r}"
            assert "cqrs_booking" in line, f"Log line missing component name: {line!r}"
            if "booking success" in line:
                success_line_found = True
                assert (
                    "INFO" in line
                ), f"Success log line must carry INFO level: {line!r}"

        assert success_line_found, "No log line contained 'booking success'"

        # AND: No log line contains client identifiers or booking details.
        all_output = "\n".join(formatted_lines)
        assert (
            "Client-X99-Z" not in all_output
        ), "Client identifier must not appear in logs"
        assert "2027-06-20" not in all_output, "Arrival date must not appear in logs"
        assert "2027-06-25" not in all_output, "Departure date must not appear in logs"
        assert "2027-06-21" not in all_output, "Unavailable date range must not appear"
        assert (
            "Luxury-Penthouse-777" not in all_output
        ), "Room name must not appear in logs"
    finally:
        logger.removeHandler(handler)
        logger.setLevel(original_level)
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


# ---------------------------------------------------------------------------
# BOOKING-INFRA-001.3-S2
# ---------------------------------------------------------------------------


def test_booking_infra_001_3_s2_failed_booking_logs_safely_no_details(
    monkeypatch,
):
    """BOOKING-INFRA-001.3-S2: Failed booking logs safely.

    GIVEN: Application logging is enabled.
           The booking fails due to overlap or validation.

    WHEN: The booking is rejected.

    THEN: Logs record a timestamp, component, and "failure" outcome.
          Logs exclude client identifiers and booking details.
          The user receives appropriate specific feedback.
    """
    import re

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[1] / "src")
    )

    from cqrs_booking.app import create_app_from_env

    runtime_format = "%(asctime)s %(name)s %(levelname)s %(message)s"
    timestamp_re = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d+")

    import tempfile

    # Use a temporary database to avoid conflicts
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp_path = tmp.name

    monkeypatch.setenv("DATABASE_PATH", tmp_path)

    # Create app using environment with temp database
    app = create_app_from_env()
    client = app.test_client()

    # Seed the room before any bookings with a distinctive name
    conn = sqlite3.connect(tmp_path)
    conn.execute("INSERT INTO rooms(name) VALUES (?)", ("Ocean-Villa-999",))
    conn.commit()
    conn.close()

    # Pre-populate with a reservation so the booking will fail due to overlap
    client.post(
        "/book",
        data={
            "room": "Ocean-Villa-999",
            "arrival": "2027-06-10",
            "departure": "2027-06-15",
            "client_identifier": "C456",
        },
    )

    formatted_lines = []

    class _FormattedCapture(logging.Handler):
        def __init__(self):
            super().__init__()
            self.setFormatter(logging.Formatter(runtime_format))

        def emit(self, record):
            formatted_lines.append(self.format(record))

    logger = logging.getLogger("cqrs_booking")
    original_level = logger.level
    handler = _FormattedCapture()
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)

    try:
        # WHEN: A booking request overlaps with an existing reservation.
        response = client.post(
            "/book",
            data={
                "room": "Ocean-Villa-999",
                "arrival": "2027-06-12",
                "departure": "2027-06-17",
                "client_identifier": "C789",
            },
        )

        # THEN: Rejection response is returned.
        assert response.status_code == 200
        body = response.data.decode()
        assert "Booking Failed" in body
        assert "Room not available" in body

        # AND: At least one application log record was emitted.
        assert formatted_lines, "Expected at least one log line from cqrs_booking"

        # AND: Every formatted log line has a timestamp, the component name,
        #      and a failure-level keyword — matching the runtime format.
        failure_line_found = False
        for line in formatted_lines:
            assert timestamp_re.match(line), f"Log line missing timestamp: {line!r}"
            assert "cqrs_booking" in line, f"Log line missing component name: {line!r}"
            if "booking failure" in line:
                failure_line_found = True
                assert (
                    "ERROR" in line
                ), f"Failure log line must carry ERROR level: {line!r}"

        assert failure_line_found, "No log line contained 'booking failure'"

        # AND: No log line contains client identifiers or booking details.
        all_output = "\n".join(formatted_lines)
        assert "C789" not in all_output, "Client identifier must not appear in logs"
        assert "2027-06-12" not in all_output, "Arrival date must not appear in logs"
        assert "2027-06-17" not in all_output, "Departure date must not appear in logs"
        assert "Ocean-Villa-999" not in all_output, "Room name must not appear in logs"

    finally:
        logger.removeHandler(handler)
        logger.setLevel(original_level)
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

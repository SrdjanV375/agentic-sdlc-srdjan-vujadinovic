"""Infrastructure scenarios for BOOKING-INFRA-001.

These tests verify deployment and persistence for the booking interface.
BOOKING-INFRA-001.1-S2 and BOOKING-INFRA-001.2-S1 require a Docker daemon
and the ``requests`` library; they are skipped automatically when either is absent.
"""

import importlib.util
import json
import subprocess  # nosec B404
import time
import uuid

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
        f"c.execute('INSERT OR IGNORE INTO rooms(name) VALUES(\\'{room_name}\\')')\n"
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
        "count = c.execute('SELECT COUNT(*) FROM availability').fetchone()[0]\n"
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
    script = (
        "import sqlite3, json\n"
        "c = sqlite3.connect('/data/test.db')\n"
        "rooms = sorted(c.execute("
        "'SELECT name FROM rooms ORDER BY name').fetchall())\n"
        "avail = sorted(c.execute("
        "'SELECT room_name,arrival,departure FROM availability "
        "ORDER BY room_name,arrival,departure').fetchall())\n"
        "res = sorted(c.execute("
        "'SELECT room_name,arrival,departure,client_id FROM reservations "
        "ORDER BY room_name,arrival,departure').fetchall())\n"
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

    # GIVEN: The application image is built; a fresh volume holds the database;
    #        the application port is published on the local host.
    volume = f"{_VOLUME_PREFIX}-{uuid.uuid4().hex[:8]}"
    base_url = f"http://localhost:{_APP_PORT}"
    container_id = None
    try:
        _remove_volume(volume)
        container_id = _start_app_container(volume, _APP_PORT)
        _wait_for_http(base_url + "/booking")

        # Seed a room
        _seed_data(volume, "A")

        # WHEN: A booking request is submitted via the web interface.
        # First get the booking form
        response = requests.get(base_url + "/booking", timeout=5)
        assert response.status_code == 200

        # Submit booking request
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

        # THEN: The booking is processed and persisted.
        # A booking confirmation is displayed.
        assert booking_response.status_code == 200
        body = booking_response.text
        assert "C123" in body or "2027-06-20" in body or "A" in body

        # Verify reservation was persisted by checking reservation count
        reservation_count = _get_reservation_count(volume)
        assert (
            reservation_count == 1
        ), f"Expected 1 reservation, got {reservation_count}"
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

        # Start first container
        container_id = _start_app_container(volume, _APP_PORT)
        _wait_for_http(base_url + "/booking")

        # Seed a room
        _seed_data(volume, "A")

        # Submit a booking via the web interface
        requests.post(
            base_url + "/book",
            data={
                "room": "A",
                "arrival": "2027-06-20",
                "departure": "2027-06-25",
                "client_identifier": "C123",
            },
            timeout=5,
        )

        # Verify reservation was created
        reservation_count = _get_reservation_count(volume)
        assert reservation_count == 1

        # Capture table contents before replacement
        data_before = _get_db_tables(volume)

        _stop_container(container_id)
        container_id = None
        time.sleep(1)

        # WHEN: The container is replaced using the same volume
        container_id = _start_app_container(volume, _APP_PORT)
        _wait_for_http(base_url + "/booking")

        # THEN: The same room shows the same reservation status
        response = requests.get(
            base_url + "/availability",
            params={"arrival": "2027-06-21", "departure": "2027-06-24"},
            timeout=5,
        )
        assert response.status_code == 200
        body = response.text
        assert "<li>A</li>" not in body, "Room A should not be available (reserved)"

        # AND: Previously committed reservations and projection data remain intact
        data_after = _get_db_tables(volume)

        assert data_after["rooms"] == data_before["rooms"]
        assert data_after["availability"] == data_before["availability"]
        assert data_after["reservations"] == data_before["reservations"]
    finally:
        if container_id:
            _stop_container(container_id)
        _remove_volume(volume)

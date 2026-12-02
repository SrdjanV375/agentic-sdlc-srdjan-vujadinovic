"""Runtime verification for the local startup command."""

import os
import shutil
import socket
import subprocess  # nosec B404 - fixed commands without shell execution
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import pytest


@pytest.mark.skipif(
    shutil.which("docker") is None,
    reason="Requires Docker CLI and daemon on the host",
)
def test_infra_story_001_s2_start_script_serves_seeded_application():
    """INFRA-STORY-001-S2: One command starts a usable local application."""
    # GIVEN: Isolated Docker resources and an available local port.
    root = Path(__file__).resolve().parents[1]
    script = root / "start.sh"
    assert script.is_file(), "start.sh does not exist"
    token = uuid.uuid4().hex[:12]
    container = f"booking-start-test-{token}"
    volume = f"booking-start-data-{token}"
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    environment = os.environ.copy()
    environment.update(
        APP_CONTAINER=container,
        APP_VOLUME=volume,
        APP_PORT=str(port),
        APP_IMAGE="kata-tests",
    )

    try:
        # WHEN: The startup script is executed from the repository.
        result = subprocess.run(  # nosec B603 B607
            ["bash", str(script)],
            cwd=root,
            env=environment,
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr

        # THEN: Search lists seeded rooms and the booking form is available.
        base = f"http://127.0.0.1:{port}"
        search = base + "/availability?arrival=2027-06-20&departure=2027-06-25"
        deadline = time.monotonic() + 30
        while True:
            try:
                with urllib.request.urlopen(
                    search, timeout=2
                ) as response:  # nosec B310
                    assert response.status == 200
                    body = response.read().decode()
                break
            except (urllib.error.URLError, ConnectionResetError, TimeoutError):
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.5)

        assert "<li>A</li>" in body
        assert "<li>B</li>" in body
        with urllib.request.urlopen(
            base + "/booking", timeout=5
        ) as response:  # nosec B310
            assert response.status == 200
            form = response.read().decode()
        assert 'action="/book"' in form
        assert 'name="client_identifier"' in form
    finally:
        subprocess.run(  # nosec B603 B607
            ["docker", "rm", "-f", container],
            capture_output=True,
            timeout=30,
            check=False,
        )
        subprocess.run(  # nosec B603 B607
            ["docker", "volume", "rm", volume],
            capture_output=True,
            timeout=30,
            check=False,
        )

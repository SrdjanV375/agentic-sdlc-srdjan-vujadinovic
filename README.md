# CQRS Booking

A locally runnable room-booking application for one hotel, built with Python 3.12,
Flask, SQLite and Docker. Search available rooms, reserve a room, and see availability
change immediately after a successful booking.

**Author:** Srdjan Vujadinovic. **Course:** Agentic SDLC, Module 6, issue #13.

## Features

- Search availability for an arrival/departure interval.
- Book an existing room with a non-empty client identifier.
- Reject overlapping reservations, invalid dates and unknown rooms.
- Allow a new stay to start on the previous stay's departure date.
- Commit the reservation and availability projection together, or roll both back.
- Keep data on a Docker volume and log operation outcomes without booking details.

## Quick start

Prerequisites: Git, a running Docker Engine or Docker Desktop, and Bash.
Use a Linux/macOS terminal or WSL with Docker integration on Windows.
The first build requires internet access to download the base image and dependencies.

```bash
git clone --branch feature/final-project https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic.git
cd agentic-sdlc-srdjan-vujadinovic
bash start.sh
```

This checks Docker, builds the image, prepares rooms **A** and **B**, and starts the
application with persistent storage. Wait a few seconds for HTTP startup, then open:

- Search: <http://localhost:5000/availability>
- Booking: <http://localhost:5000/booking>

The project branch is used while Module 6 is under review. After merging, `main`
can be used instead. Opening `/` does not display a home page.

Search for 2027-06-20 to 2027-06-25. On a fresh database, A and B are available.
Book A for those dates with client identifier `DEMO-001`, then repeat the search:
only B remains. Arrival is inclusive; departure is exclusive.

```bash
docker logs cqrs-booking-app
docker stop cqrs-booking-app
docker start cqrs-booking-app
```

Stopping or restarting preserves data. `start.sh` refuses to overwrite an existing
container. See the [run guide](docs/running.md) for fresh demos, configuration,
container replacement and backup.

## Build and test

```bash
docker build -t kata-tests .
docker run --rm kata-tests
```

The image's default command runs pytest. Application mode explicitly uses
`python -m cqrs_booking`, as performed by `start.sh`.
Tests that launch additional Docker containers are skipped inside the ordinary
test container. Run them on a Docker-enabled host using the
[complete testing instructions](docs/testing.md); a skipped test is not a pass.

## Architecture and requirements

One modular application separates commands from queries. `WriteRegistry` owns
authoritative reservations; the availability read projection is updated synchronously
within the same SQLite transaction. No event broker or separate microservices are required.

- [arc42 architecture](docs/architecture/01-introduction-and-goals.md)
- [Story inventory and priorities](docs/user-stories/README.md)
- [Availability scenarios](docs/user-stories/availability.md)
- [Booking scenarios](docs/user-stories/booking.md)
- [Supporting infrastructure scenarios](docs/user-stories/infrastructure.md)

The client identifier associates a booking with a caller-supplied value; it is not
an authenticated identity. Reservation IDs are internal database keys. The current
UI has no reservation-list, cancellation, payment or room-administration screen.
Rooms A and B are small initial demo data, not a database limit.

## Documentation website

Sphinx publishes the overview, operating instructions, all 12 arc42 chapters,
diagrams and story bundles. The build follows the Module 6 course starter.

```bash
python3 -m venv .venv-docs
.venv-docs/bin/python -m pip install -r docs/requirements.txt
.venv-docs/bin/python -m sphinx -n -W --keep-going -b html docs docs/_build/html
.venv-docs/bin/python -m http.server 8000 --directory docs/_build/html
```

Open <http://localhost:8000>. See [documentation publishing](docs/documentation.md).
The intended [GitHub Pages site](https://srdjanv375.github.io/agentic-sdlc-srdjan-vujadinovic/)
becomes available after Pages is enabled and its deployment succeeds; its existence
is not implied by a successful local build.

## Delivery workflow and license

Application CI builds Docker and runs container tests on every push and on pull
requests to `main`. Documentation has a separate strict Sphinx build and Pages
deployment workflow. Test names and commit messages reference story/scenario IDs.
See [testing and evidence](docs/testing.md) for the distinction between regression
coverage and test-first development.

Licensed under the [MIT License](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/blob/feature/final-project/LICENSE).

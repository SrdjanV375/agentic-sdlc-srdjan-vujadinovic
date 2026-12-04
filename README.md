# CQRS Booking

A locally runnable room-booking application for one hotel, built with Python 3.12,
Flask, SQLite and Docker. Search available rooms, reserve a room, and see availability
change immediately after a successful booking.

The application provides a single web interface for availability search, booking,
room browsing and reservation management through a read-only register. All screens
share the same database, so a successful booking is immediately reflected in search.

For architecture, user stories and operating guides, visit the
[project documentation](https://srdjanv375.github.io/agentic-sdlc-srdjan-vujadinovic/).
The sections below explain how to start the application and run its tests.

## Features

- Search availability for an arrival/departure interval.
- Browse actual rooms and inspect saved reservations, client identifiers and stay dates.
- Find reservations by exact client identifier, optionally combined with a room filter.
- Filter the reservation register by room, or return to All rooms.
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
git clone https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic.git
cd agentic-sdlc-srdjan-vujadinovic
bash start.sh
```

This checks Docker, builds the image, prepares rooms **A** and **B**, and starts
one application container with persistent storage.

After startup, open `http://localhost:5000/availability` in a browser **on the
machine running Docker**. In an Ubuntu virtual machine, use the browser inside
Ubuntu. The page navigation provides **Availability**, **Booking**, **Rooms** and
**Reservations**; these are pages of the same application, not separate containers.

`localhost` is your own machine, not a public demo website. The address works only
while the application is running. If the default container already exists, resume
it with `docker start cqrs-booking-app` instead of repeating setup.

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

## Direct Docker startup (alternative)

Choose **either** `bash start.sh` above **or** the commands below. These are two
ways to start the same application, not two required services. Both use the same
container name, volume and port. If `cqrs-booking-app` already exists, resume it
with `docker start cqrs-booking-app`; do not run a second setup sequence.

```bash
docker build -t cqrs-booking .
docker volume create cqrs-booking-data
docker run --rm \
  -v cqrs-booking-data:/data \
  -e DATABASE_PATH=/data/booking.db \
  cqrs-booking python -m cqrs_booking.seed
docker run -d --name cqrs-booking-app \
  -p 127.0.0.1:5000:5000 \
  -v cqrs-booking-data:/data \
  -e DATABASE_PATH=/data/booking.db \
  cqrs-booking python -m cqrs_booking
```

The seed command runs a temporary container and removes it when finished.
The final command starts the one long-running application container. Its four
screens are available on port 5000: `/availability`, `/booking`, `/rooms` and
`/reservations`. SQLite uses a persistent volume; it is not another container.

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

## Technology stack

| Area | Technology and purpose |
|---|---|
| Application | Python 3.12 and Flask for HTTP routes and application services |
| Interface | Server-rendered Jinja HTML, CSS and a small filter-submit script |
| Persistence | SQLite for rooms, reservations and the availability projection |
| Deployment | One Docker application container and a named database volume |
| Testing | pytest for service, HTTP integration and Docker runtime scenarios |
| Quality checks | pre-commit, Black, isort, Ruff and Bandit |
| Delivery | GitHub Actions for application CI and documentation deployment |
| Documentation | Sphinx, MyST Markdown, arc42 and PlantUML/SVG diagrams |
| Development agents | Kiro CLI profiles for requirements, architecture, TDD, Git, CI/CD and orchestration |

## Architecture and requirements

One modular application separates commands from queries. `WriteRegistry` owns
authoritative reservations; the availability read projection is updated synchronously
within the same SQLite transaction. No event broker or separate microservices are required.

```text
Browser
  |
  v
One Docker application container
  Flask routes + Jinja templates
    |-- CommandService --> WriteRegistry --> ReadRegistry notification
    |-- QueryService ---------------------> availability projection
    `-- Overview queries -----------------> rooms and reservations
  |
  v
SQLite database file on a persistent Docker volume
```

The command and query components are separated in code. They do not need
separate Docker containers. All four screens belong to the same application;
starting another application container creates another instance of those screens.


- [arc42 architecture](docs/architecture/01-introduction-and-goals.md)
- [Story inventory and priorities](docs/user-stories/README.md)
- [Availability scenarios](docs/user-stories/availability.md)
- [Booking scenarios](docs/user-stories/booking.md)
- [Supporting infrastructure scenarios](docs/user-stories/infrastructure.md)
- [Room and reservation overview](docs/user-stories/overview.md)
- [Reservation filtering](docs/user-stories/reservation-filter.md)
- [Client reservation search](docs/user-stories/client-reservation-search.md)

The client identifier associates a booking with a caller-supplied value; it is not
an authenticated identity. Reservation IDs are internal database keys. The local
reservation register shows caller-supplied client identifiers and stay dates.
Cancellation, payment and room-administration screens are outside the current scope.
Rooms A and B are small initial demo data, not a database limit.

## AI-assisted development

This project was developed with AI-agent assistance and developer review as part
of the Agentic SDLC course. The repository contains reusable Kiro agent profiles;
the table describes their responsibilities, not a claim that every change was
made autonomously or that every historical test was written first.

| Agent configuration | Responsibility |
|---|---|
| [git-agent](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/blob/08bf223185e7c8729bc3f2b6481896b58eca8f8a/.kiro/agents/git-agent.json) | Git workflow, focused commits and delivery checks |
| [architecture-agent](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/blob/08bf223185e7c8729bc3f2b6481896b58eca8f8a/.kiro/agents/architecture-agent.json) | arc42 architecture and diagram maintenance |
| [requirements-agent](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/blob/08bf223185e7c8729bc3f2b6481896b58eca8f8a/.kiro/agents/requirements-agent.json) | Story decomposition, priorities and local Docker requirements |
| [cicd-agent](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/blob/08bf223185e7c8729bc3f2b6481896b58eca8f8a/.kiro/agents/cicd-agent.json) | Docker-based CI configuration |
| [tdd-bdd-agent](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/blob/08bf223185e7c8729bc3f2b6481896b58eca8f8a/.kiro/agents/tdd-bdd-agent.json) | Scenario tests and RED → GREEN → REFACTOR work |
| [story-orchestrator](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/blob/97ec5aa72221a72835c3440f2cffbc3bb571aff7/.kiro/agents/story-orchestrator.json) | Sequential TDD/Git delegation and independent result checks |

The recorded room-filter and client-search runs show `story-orchestrator` invoking the
TDD/BDD agent for individual scenarios and the Git agent for checked commits,
with independent CI verification between cycles. See
[orchestrator usage](docs/orchestrator/README.md),
[the run log](docs/orchestrator/run-log.md) and
[verification evidence](docs/evidence.md).

Kiro CLI and account access are needed to use agents, but **not to run the
application**. From the repository root, with Kiro CLI installed and signed in:

```bash
kiro-cli chat --agent git-agent
kiro-cli chat --agent story-orchestrator "dry-run: show the implementation queue"
```

Profiles load from `.kiro/agents/`; the original chat session is not required.
GitHub write access is needed for delivery, not for reading the project.

## Documentation website

Sphinx publishes the overview, operating instructions, all 12 arc42 chapters,
diagrams and story bundles. The build follows the Module 6 course starter.

```bash
python3 -m venv .venv-docs
.venv-docs/bin/python -m pip install -r docs/requirements.txt
.venv-docs/bin/python -m sphinx -n -W --keep-going -b html docs docs/_build/html
.venv-docs/bin/python -m http.server 8000 --directory docs/_build/html
```

The last command starts an optional local documentation preview and keeps the
terminal occupied. While it is running, open `http://localhost:8000` in a browser
on the same machine; stop the preview with Ctrl+C. This is separate from the
application on port 5000. To read documentation without running anything locally,
use the [published Sphinx site](https://srdjanv375.github.io/agentic-sdlc-srdjan-vujadinovic/).
See [documentation publishing](docs/documentation.md) for details.
During Module 6 review, successful pushes to `feature/final-project` can publish
the site before merge. Successful pushes to `main` can also publish it; pull
requests only build it. Availability requires a successful Pages deployment.

## Project structure

```text
.github/workflows/       Application CI and documentation deployment
.kiro/agents/            Agent configurations and prompts
docs/
  architecture/         All 12 arc42 chapters and diagrams
  user-stories/         Story inventory and scenario bundles
  orchestrator/         Agent usage and recorded delegation evidence
  evidence.md           Verification baselines and their limits
  conf.py               Sphinx configuration
  index.rst             Documentation navigation
  running.md            Startup, demonstration and persistence
  testing.md            Container and host test instructions
  documentation.md      Documentation build and publication
src/cqrs_booking/       Flask application, CQRS services and initial data
tests/                  Scenario and infrastructure tests
scripts/hooks/          Repository validation hooks
Dockerfile              Application and test image
start.sh                Build, seed and start the application
requirements.txt        Application and test dependencies
LICENSE                 MIT license
```

## Delivery workflow

Application CI builds Docker and runs container tests on every push and on pull
requests to `main`. Documentation has a separate strict Sphinx build and Pages
deployment workflow. Test names and commit messages reference story/scenario IDs.
See [testing and evidence](docs/testing.md) for the distinction between regression
coverage and test-first development.

## License

Released under the [MIT License](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/blob/08bf223185e7c8729bc3f2b6481896b58eca8f8a/LICENSE).

## Author

**Srdjan Vujadinovic**

- GitHub: [SrdjanV375](https://github.com/SrdjanV375)
- Questions and bug reports: [GitHub Issues](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/issues)

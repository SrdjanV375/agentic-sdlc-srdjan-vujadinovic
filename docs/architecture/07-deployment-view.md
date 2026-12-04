# 7. Deployment View

## Planned Deployment Architecture

The application runs locally in Docker for development and testing. This section retains its original heading anchor for story traceability.

![Deployment View](diagrams/deployment.svg)

PlantUML source: [deployment.puml](diagrams/deployment.puml)

### Docker Host
Contains one Docker application container and one persistent volume:
- **CQRS Booking Container** — Docker container running the Flask web application
- **Persistent Volume** — Docker volume mounting the SQLite database file for rooms, reservations, and read projection

### External Actors
- **Hotel User** — Accesses the application through a browser over HTTP

### Execution Modes

| Mode | Behavior |
|------|----------|
| Application | Flask serves HTTP; runs in Docker container with volume mounted |
| CI Testing | pytest runs inside the test container and exits after completion |

The implementation uses `start.sh` to build the image, seed rooms and launch the application. SQLite is mounted at `/data/booking.db` on a named volume. Application CI builds and tests the image on every push; documentation deployment is a separate workflow. See [running instructions](../running.md) and [testing](../testing.md).

## Runtime topology and temporary containers

The Module 2 deployment design specified one Flask application container and
one persistent SQLite volume. The implementation preserves that topology.
Command and query services are Python components inside the application, not
separate Docker services. The HTML interface is served by Flask in that same
container; there is no separate frontend or database-server container.

| Resource | Lifetime | Purpose |
|---|---|---|
| `cqrs-booking-app` | Long-running until stopped | All four application screens and their services |
| Seed container | Temporary, removed with `--rm` | Add initial rooms if absent |
| Test containers | Temporary, controlled by test commands | Run pytest or exercise startup/persistence |
| `cqrs-booking-data` volume | Persists until explicitly removed | SQLite data; not a container |

`start.sh` and direct Docker instructions are alternative startup methods for
this topology. Choosing custom names/ports can create extra complete application
instances, but these are not part of the required deployment. The test image
name `kata-tests` identifies an image used for verification, not a second
permanent application service. Sphinx/GitHub Pages hosts static documentation
separately and is not a local application container.

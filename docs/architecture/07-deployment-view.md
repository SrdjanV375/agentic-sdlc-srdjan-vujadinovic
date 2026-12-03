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

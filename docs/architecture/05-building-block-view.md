# 5. Building Block View

## Containers

Here, **C4 container** means an application or data store in the architecture
model, not necessarily a Docker container. The Web Application runs in the one
Docker application container. The Booking Database is an embedded SQLite file
on its mounted volume, not a second Docker container. See the
[deployment view](07-deployment-view.md) for the physical runtime topology.

The system is packaged as one Flask application using SQLite for persistence.

![C4 Container View](diagrams/c4-container.svg)

PlantUML source: [c4-container.puml](diagrams/c4-container.puml)

| Container | Technology | Responsibility |
|-----------|------------|----------------|
| Web Application | Python / Flask | Handles searches and reservations via HTTP routes and HTML rendering |
| Booking Database | SQLite | Embedded database file for rooms, reservations and the availability read projection |

## Components

The core search/booking design contains five key components; the local
OverviewQueries extension is described below.

![C4 Component View](diagrams/c4-component-booking.svg)

PlantUML source: [c4-component-booking.puml](diagrams/c4-component-booking.puml)

| Component | Technology | Responsibility |
|-----------|------------|----------------|
| Web Interface | Flask | Renders HTML forms and pages, routes HTTP requests to services |
| Command Service | Python | Processes booking commands, validates inputs, performs overlap checks against authoritative reservations |
| WriteRegistry | Python | Stores authoritative reservations in SQLite within a serialized transaction |
| ReadRegistry | Python | Maintains the availability read projection; updated synchronously within the booking transaction |
| Query Service | Python | Finds available rooms for date ranges by querying ReadRegistry |

## Component Dependencies

- **Web Interface** → **Command Service** — Submits bookings
- **Command Service** → **WriteRegistry** — Checks overlaps and writes reservations
- **WriteRegistry** → **ReadRegistry** — Notifies synchronously within the booking transaction
- **Web Interface** → **Query Service** — Requests available rooms
- **Query Service** → **ReadRegistry** — Reads availability

The command and query paths are strictly separated per CQRS. ReadRegistry updates occur in the same transaction as reservation writes to maintain consistency.


## Local overview extension

`OverviewQueries` is an additional query component used by GET `/rooms` and
`/reservations`. It reads existing room/reservation tables through short-lived
read-only SQLite connections. Its `reservations(room=None, client=None)` method accepts optional room and
client identifiers. Supplied filters use bound SQL parameters and combine with
AND; an empty client leaves the room restriction intact. Results retain arrival
date/reference ordering. Room filtering and client lookup change no write path. It does
not use or invoke command operations.
The original C4 diagrams describe the core search/booking flows; this Module 6
inspection extension adds no container, database or external service.
Shared Jinja templates and local CSS provide navigation and responsive presentation.

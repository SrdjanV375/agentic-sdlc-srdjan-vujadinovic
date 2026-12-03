# Running and demonstrating the application

## Prerequisites and startup

Use Bash with Git and a running Docker daemon. No host Python is needed to run
the application. On Windows use WSL with Docker Desktop integration; the Bash
script is not a PowerShell command. Run these commands at the repository root:

```bash
docker info
bash start.sh
```

Open `/availability` and `/booking` on <http://localhost:5000> after startup.
The script creates rooms A and B only if absent. It does not delete existing
rooms, bookings or projection rows. Its printed message means the container has
started; the web server may need a few more seconds to accept requests.

## Room and reservation views

The main navigation links availability, booking, rooms and reservations. `/rooms`
shows actual configured room names. `/reservations` shows saved reservation IDs,
client identifiers and stay dates, including the reservation just submitted.
Use the room selector to filter the register (`/reservations?room=A`) or choose
All rooms. A room without reservations shows an empty state. These are read-only
views; they do not cancel bookings or change availability.
The initial dataset remains A and B. The register has no authentication and is
intended for the local demonstration with synthetic client identifiers.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `APP_IMAGE` | `cqrs-booking` | Image built by the startup script |
| `APP_CONTAINER` | `cqrs-booking-app` | Application container name |
| `APP_VOLUME` | `cqrs-booking-data` | Persistent Docker volume |
| `APP_PORT` | `5000` | Host port, bound to 127.0.0.1 |
| `DATABASE_PATH` | `/data/booking.db` in the script | SQLite location inside the container |

The application itself defaults to `booking.db` when `DATABASE_PATH` is absent.
The startup script supplies `/data/booking.db` explicitly. Choose a different
`APP_PORT` if 5000 is occupied. For an independent, empty demonstration:

```bash
APP_CONTAINER=cqrs-booking-demo APP_VOLUME=cqrs-booking-demo-data APP_PORT=5001 bash start.sh
```

Use unused names for a genuinely fresh database. Reusing a volume intentionally
retains previous bookings. Open <http://localhost:5001/availability> for this example.

## Demonstration sequence

On a fresh volume, use the browser and the same date range throughout:

| Action | Expected result |
|---|---|
| Search 2027-06-20 to 2027-06-25 | Rooms A and B |
| Book A, those dates, client DEMO-001 | Confirmation containing the submitted details |
| Repeat the search | Only B |
| Open Reservations and select A | A's reservation is visible |
| Select B, then All rooms | Empty filtered state, then A's reservation again |
| Book A again for overlapping dates | Room-not-available error, no second reservation |
| Book A for 2027-06-25 to 2027-06-28 | Success: adjacent stays do not overlap |
| Submit arrival after departure | Validation error |
| Submit room UNKNOWN with valid dates/client | Room-not-found error |

Browser `required` fields may block empty input before submission. Automated HTTP
tests also cover requests that bypass browser validation. Transaction rollback,
logging privacy and container replacement are covered by automated tests rather
than inferred from a screenshot.

## Persistence and replacement

For the default container:

```bash
docker stop cqrs-booking-app
docker start cqrs-booking-app
```

To replace that container after a source update while retaining its data:

```bash
docker stop cqrs-booking-app
docker rm cqrs-booking-app
bash start.sh
```

These commands remove only the named container, not the volume. Do not remove the
volume when you want to preserve reservations. Custom names must be used consistently.

For a local backup, stop the default container before copying the SQLite file:

```bash
docker stop cqrs-booking-app
docker cp cqrs-booking-app:/data/booking.db ./booking-backup.db
docker start cqrs-booking-app
```

Restore only when deliberately replacing the current data: stop the container,
copy the saved file back with `docker cp ./booking-backup.db cqrs-booking-app:/data/booking.db`,
then start it. Keep backups private and outside version control.

## Troubleshooting and timing

- Docker connection error: start Docker and ensure the current user can run `docker info`.
- Container already exists: resume it with `docker start`, or choose another name.
- No rooms available: check dates and existing bookings; seeding does not reset data.
- HTTP connection reset during startup: wait briefly, then inspect `docker logs` and `docker ps -a`.
- Slow first build: image downloads, dependency downloads, disk I/O and VM resources
  can contribute. Repeated builds can reuse Docker's cache. Measure a clean build
  on the demonstration environment; a fixed startup time is not guaranteed.

This is a local course application using Flask's development server. It is not
configured as a public production deployment.

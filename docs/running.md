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

## One application, four screens

The normal deployment has **one long-running application container** named
`cqrs-booking-app`, one Docker image named `cqrs-booking`, and one persistent
volume named `cqrs-booking-data`. An image is a build artifact and a volume is
storage; neither is an additional running service.

All screens use the same application and database:

| Screen | Default URL |
|---|---|
| Availability | <http://localhost:5000/availability> |
| Booking | <http://localhost:5000/booking> |
| Rooms | <http://localhost:5000/rooms> |
| Reservations | <http://localhost:5000/reservations> |

`start.sh` first runs a temporary seed container with `--rm`. It completes and
is removed before the long-running application starts. Test commands can create
additional temporary containers; they are verification resources, not services
needed for normal application use.

The README's direct Docker commands are an alternative to `start.sh`, not an
additional deployment step. Use one startup method. A different browser path
opens another screen, not another container.

## Room and reservation views

The main navigation links availability, booking, rooms and reservations. `/rooms`
shows actual configured room names. `/reservations` shows saved reservation IDs,
client identifiers and stay dates, including the reservation just submitted.
Use the room selector to filter the register (`/reservations?room=A`) or choose
All rooms. Enter a client identifier (for example `DEMO001`) and click Search
to find that client's stays. Matching is exact and case-sensitive. Room and client
filters combine with AND; Clear filters resets both. For example,
`/reservations?room=A&client=DEMO001` shows only that client's room A stays.
An unmatched filter shows an empty state. These are read-only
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
`APP_PORT` if 5000 is occupied, before starting the application; all screens then
use that chosen port. The default demo uses port 5000.

Custom container and volume names are optional, advanced configuration. Starting
with a different container name while the original is running creates another
instance of the **whole application**, not a booking-only or search-only service.
Different volumes hold independent data. Containers mounting the same volume and
using the same database path share its data. No second instance is required for
the course demo. Reusing the default volume retains previous bookings; seeding
never resets it.

## Inspect existing containers

These commands only inspect state; they do not stop or delete anything:

```bash
docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Ports}}\t{{.Status}}'
docker inspect cqrs-booking-app --format '{{json .Mounts}}'
```

For another named container, replace `cqrs-booking-app` in the inspect command.
Compare the image, published port and mounted volume. Earlier examples used names
such as `cqrs-booking-manual` or `cqrs-booking-demo`; those are optional copies,
not required components. Do not remove their volumes without checking whether
they contain reservations you want to keep.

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
- Container already exists: resume it with `docker start cqrs-booking-app`; use the replacement procedure above after code changes.
- No rooms available: check dates and existing bookings; seeding does not reset data.
- HTTP connection reset during startup: wait briefly, then inspect `docker logs` and `docker ps -a`.
- Slow first build: image downloads, dependency downloads, disk I/O and VM resources
  can contribute. Repeated builds can reuse Docker's cache. Measure a clean build
  on the demonstration environment; a fixed startup time is not guaranteed.

This is a local course application using Flask's development server. It is not
configured as a public production deployment.

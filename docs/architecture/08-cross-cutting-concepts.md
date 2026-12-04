# 8. Cross-cutting Concepts

## Input Validation

- **Availability searches** — Valid arrival and departure dates, with arrival before departure
- **Bookings** — Same date validation, plus non-empty client identifier and existing room (implemented project validation rules)

Validation happens before executing the query or booking command.

## Transaction Handling

- **Per-booking transaction** — Each booking attempt uses its own serialized write transaction
- **Overlap check** — Command Service uses WriteRegistry to check authoritative reservations within the transaction, before insertion
- **Atomic update** — Reservation insertion and ReadRegistry update happen within the same transaction
- **Commit after projection** — Commit occurs only after the read projection is updated
- **Rollback on failure** — Any failure triggers rollback of both writes

## Error Handling

- **Booking conflicts** — Display "Room not available for the selected dates"
- **Availability failures** — Display "Unable to complete the request; please try again."
- **Booking failures** — Display "Booking failed. Please try again."; an unavailable request database returns HTTP 503
- **Overview failures** — Display "Unable to load the overview. Please try again." with HTTP 503
- Technical failure feedback and application logs exclude exception details

## Logging

- Logs include timestamps, component names, and operation results
- Client identifiers and booking details are excluded from logs
- Only high-level operations (search, booking attempt, success/failure) are logged

## Configuration

- **SQLite database path** — Configured via `DATABASE_PATH`; no configuration-file reader is implemented
- Configuration is loaded at application startup

The availability database path is captured at startup; each search opens and
closes its own connection. Booking and overview handlers read `DATABASE_PATH`
when handling a request. Keep the environment stable while the application runs.

## Authentication

No user authentication or roles are planned. Client identifier is used for booking tracking but is not verified as a secure identity.

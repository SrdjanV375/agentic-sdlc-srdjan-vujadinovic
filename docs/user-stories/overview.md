# OVERVIEW-STORY-001 — Inspect rooms and reservations

AS A local application user
I WANT to see the room inventory and saved reservations
SO THAT I can see which rooms exist and who booked each stay.

- Priority: Supporting; requested Module 6 extension, not an original kata requirement.
- Requirements status: Requested by the project owner; not instructor-reviewed.
- Implementation status: Implemented; verify the current commit with the full host suite.
- Dependencies: AVAILABILITY-STORY-001, BOOKING-STORY-001, INFRA-STORY-001.
- Architecture: [interfaces](../architecture/03-context-and-scope.md),
  [components](../architecture/05-building-block-view.md),
  [deployment](../architecture/07-deployment-view.md).

## Scenario S1 — Read the room inventory

**Scenario ID:** OVERVIEW-STORY-001-S1

**GIVEN** a local database containing rooms,
**WHEN** the user opens `/rooms`,
**THEN** all actual room names and their count are displayed in name order,
without modifying stored data. The inventory does not imply date-specific availability.

## Scenario S2 — Inspect saved bookings

**Scenario ID:** OVERVIEW-STORY-001-S2

**GIVEN** the existing booking workflow and local database,
**WHEN** the user opens `/reservations` before and after a successful booking,
**THEN** the empty register shows a clear empty state; after booking it shows the
reservation reference, room, client identifier, arrival and departure. Values are
HTML-escaped and reading the register does not modify data. Entries are ordered
by arrival date and reservation ID.

## Scenario S3 — Handle overview query failures

**Scenario ID:** OVERVIEW-STORY-001-S3

**GIVEN** an inaccessible overview database,
**WHEN** an overview query is requested,
**THEN** the shared query handler returns HTTP 503 with a generic retry message
without exposing paths or SQLite exception details.

## Layer responsibilities and shared infrastructure

- INFRA: reuse the localhost Docker deployment, existing database/volume and
  `INFRA-STORY-001-S2` startup. Templates and CSS are copied with `src/` by the
  existing Dockerfile. No new service, schema migration or deployment is needed.
- BE: `OverviewQueries` in `overview.py` opens a short-lived SQLite connection
  in read-only mode. These inspection queries read existing rooms and reservations;
  the availability projection and command transaction remain unchanged.
- FE: GET routes render escaped HTML, empty/error states and shared navigation.
- E2E: S2 uses the real POST booking route, services, SQLite and subsequent GET.
  The separate local demo verifier additionally exercises real container HTTP.

These responsibilities belong to the three scenarios above. Shared infrastructure
references are not additional scenario IDs or independent user stories.

## Traceability

| Scenario | Test in `tests/test_overview.py` |
|---|---|
| OVERVIEW-STORY-001-S1 | `test_overview_story_001_s1_rooms_are_sorted_and_read_only` |
| OVERVIEW-STORY-001-S2 | `test_overview_story_001_s2_lists_bookings_safely` |
| OVERVIEW-STORY-001-S3 | `test_overview_story_001_s3_query_failure_is_generic` |

## Scope and access

The register displays stay dates, not a booking-creation timestamp: the existing
schema does not record that timestamp. Client identifiers are user-supplied,
not authenticated identities. All users of this local application can see the
register; it is not an authenticated multi-user guest portal. Continue binding
Docker to localhost. Do not use real guest personal data in a shared demonstration.

The initial room set remains A and B. The inventory reads any additional rooms
already in the database, without inventing rooms, prices, photos or amenities.

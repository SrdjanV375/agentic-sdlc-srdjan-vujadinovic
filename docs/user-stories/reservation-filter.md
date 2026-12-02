# RESERVATION-FILTER-STORY-001 — Filter reservations by room

AS A local application user
I WANT to filter the reservation register by an existing room
SO THAT I can inspect that room's stays.

- Priority: Supporting, project-owner requested extension.
- Requirements: Approved by project owner for implementation; not instructor-reviewed.
- Implementation: Not implemented.
- Dependencies: OVERVIEW-STORY-001 and the existing local Docker deployment.
- Architecture: [interfaces](../architecture/03-context-and-scope.md) and
  [components](../architecture/05-building-block-view.md).

## Shared infrastructure

Reuse INFRA-STORY-001-S2 startup, the existing SQLite volume, image, templates
and CSS. Verify the existing Docker runtime before implementation. No migration,
new service, authentication or additional seeded rooms is required.

## S1 — Filter the read query (BE)

**Scenario ID:** RESERVATION-FILTER-STORY-001-S1

**GIVEN** reservations for rooms A and B,
**WHEN** the reservation query is called with room A,
**THEN** only A's complete reservation rows are returned in the existing order,
and stored data is unchanged. Omitting the filter retains all rows. Use a bound
SQL parameter; preserve the read-only connection behavior.

## S2 — Select a room in the register (FE / integration)

**Scenario ID:** RESERVATION-FILTER-STORY-001-S2

**GIVEN** actual rooms A and B and reservations for both,
**WHEN** the user requests `/reservations?room=A`,
**THEN** the HTML register displays only A's reservations, retains A as selected,
and offers All rooms plus the actual database rooms. All rooms links/submits to
the unfiltered register. HTML escaping and read-only behavior remain intact.

## S3 — Show an empty filtered register (E2E)

**Scenario ID:** RESERVATION-FILTER-STORY-001-S3

**GIVEN** existing rooms A and B, with a reservation created for A through the
real booking service/HTTP route and none for B,
**WHEN** the user selects B in the register,
**THEN** a clear empty state is displayed, no A reservation is displayed, and
returning to All rooms displays A's reservation. Stored data remains unchanged
by either register request. Exercise real Flask routes, services and isolated SQLite.

## Implementation constraints

Use one new test at a time with actual initial results, a GREEN commit before
the next test and honest already-GREEN reporting where behavior is shared.
Existing reservation tests and unfiltered output must continue to pass.
Client identifiers remain caller-supplied; no access-control changes are included.
An unmatched filter returns an empty register, never a SQL error or an unfiltered
fallback. Do not add extra features or mark completion before verification.

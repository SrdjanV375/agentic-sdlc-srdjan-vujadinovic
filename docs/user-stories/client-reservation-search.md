# CLIENT-RESERVATION-SEARCH-STORY-001 — Filter reservations by client identifier

AS A local application user
I WANT to find reservations by client identifier
SO THAT I can inspect that client's stays.

- Priority: Supporting, project-owner requested extension matching reservation-filter pattern.
- Requirements status: Accepted by the project owner for implementation.
- Implementation status: Not implemented.
- Dependencies: OVERVIEW-STORY-001 and RESERVATION-FILTER-STORY-001.
- Architecture: [interfaces](../architecture/03-context-and-scope.md),
  [components](../architecture/05-building-block-view.md#local-overview-extension).

## Shared infrastructure

Reuse INFRA-STORY-001-S2 startup, the existing SQLite volume, image, templates
and CSS. Verify the existing Docker runtime before implementation. No migration,
new service, authentication or additional seeded rooms is required.

## S1 — Filter the reservation query by client (BE)

**Scenario ID:** CLIENT-RESERVATION-SEARCH-STORY-001-S1

**GIVEN** reservations for clients C1 and C2,
**WHEN** the reservation query is called with client C1,
**THEN** only C1's complete reservation rows are returned in the existing order,
client C2's reservations are excluded, and stored data is unchanged. Omitting the
client filter or providing an empty client parameter retains all rows.
Use a bound SQL parameter; preserve the read-only connection behavior.
Combine with existing room filter using AND logic.

## S2 — Select a client in the register (FE / integration)

**Scenario ID:** CLIENT-RESERVATION-SEARCH-STORY-001-S2

**GIVEN** actual rooms A and B, reservations for clients C1 and C2, and the
existing client identifier column in the reservations template,
**WHEN** the user requests `/reservations?client=C1`,
**THEN** the HTML register displays only C1's reservations, retains C1 in the
escaped client input field, and offers a "Clear filters" link that goes to
`/reservations` to clear both room and client filters. HTML escaping and
read-only behavior remain intact. The room filter and client filter are
independent; selecting a room AND a client returns reservations matching both
using AND logic. Submitting the form with both filters preserves both supplied
values. A missing or empty client parameter means no client restriction.

## S3 — Find and verify client reservations (E2E)

**Scenario ID:** CLIENT-RESERVATION-SEARCH-STORY-001-S3

**GIVEN** existing rooms A and B, with a reservation created for client C1
through the real booking service/HTTP route and no reservation for client UNKNOWN,
**WHEN** the user selects C1 in the client filter,
**THEN** the reservation for C1 is displayed, no UNKNOWN reservation appears,
and returning to the unfiltered register shows C1's reservation. When UNKNOWN
is selected, a clear empty state is displayed. Stored data remains unchanged
by either register request. Exercise real Flask routes, services and isolated
SQLite. Verify that querying an unknown client returns an empty set. Compare
stored data before and after the read requests to confirm read-only behavior.

## Implementation constraints

Use one new test at a time with actual initial results, a GREEN commit before
the next test and honest already-GREEN reporting where behavior is shared.
Existing reservation tests and unfiltered output must continue to pass.
Room and client filters remain caller-supplied; no access-control changes are
included. An unmatched client filter returns an empty register, never a SQL
error or an unfiltered fallback. Do not add extra features or mark completion
before verification.

## Implementation evidence

Pending implementation.

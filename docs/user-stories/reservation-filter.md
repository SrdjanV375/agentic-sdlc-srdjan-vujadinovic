# RESERVATION-FILTER-STORY-001 — Filter reservations by room

AS A local application user
I WANT to filter the reservation register by an existing room
SO THAT I can inspect that room's stays.

- Priority: Supporting, project-owner requested extension.
- Scope: Local reservation filtering extension.
- Implementation: Verified.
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

## Shared infrastructure

This story reuses the Docker deployment, SQLite volume, Flask application, Jinja
templates, and CSS from OVERVIEW-STORY-001. No new service, database table,
authentication or seeded room was added.

## Implementation evidence

Orchestrated via story-orchestrator on 2026-12-02. See
[orchestrator run log](../orchestrator/run-log.md) for full RED/GREEN evidence,
commit SHAs and CI URLs.

| Scenario | Observed initial result | GREEN commit |
|----------|------------------------|--------------|
| RESERVATION-FILTER-STORY-001-S1 | TypeError: unexpected keyword argument 'room' | `abf23e6` |
| RESERVATION-FILTER-STORY-001-S2 | AssertionError: B's reservation appeared in filtered response | `b4255d6` |
| RESERVATION-FILTER-STORY-001-S3 | Already GREEN (covered by S1+S2 implementation) | `83f6e77` |

**Post-implementation verification at commit `83f6e777cb04be95f56369173c4a2ddfb2fc13fd`:**

- Full host suite: **51 passed, 0 skipped, 0 failed**
  (42 tests outside the two infrastructure modules, plus 9 tests in those
  modules; the complete suite includes 7 Docker-dependent tests).
- Container suite (kata-tests): **44 passed, 7 skipped, 0 failed**.
  The 7 skips are pre-existing Docker-host-dependent infra tests.
- [CI](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/actions/runs/46992873211):
  success.

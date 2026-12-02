# CQRS Booking — Story Inventory

## Domains and Architecture References

| Domain | Major components | Architecture |
|--------|------------------|--------------|
| AVAILABILITY | Query Service, ReadRegistry | [Chapter 5: Components](../architecture/05-building-block-view.md#components) |
| BOOKING | Command Service, WriteRegistry, ReadRegistry | [Chapter 5: Components](../architecture/05-building-block-view.md#components) |
| INFRASTRUCTURE | Docker, SQLite, Logging | [Chapter 7: Deployment View](../architecture/07-deployment-view.md), [Chapter 8: Cross-cutting Concepts](../architecture/08-cross-cutting-concepts.md) |

The Web Interface supports both domains via HTTP routes ([Chapter 3](../architecture/03-context-and-scope.md#browser-to-application-communication-proposed-routes)).

## Prioritized Stories

| Business Priority | Story ID | User story | Core | Bundle status | Dependencies |
|-------------------|----------|------------|------|---------------|--------------|
| 1 | AVAILABILITY-STORY-001 | AS A Hotel User I WANT to find available rooms for my arrival and departure dates SO THAT I can choose a room for my stay. | Yes (Core) | Approved | None |
| 2 | BOOKING-STORY-001 | AS A Hotel User I WANT to reserve an available room using my client identifier and stay dates SO THAT the room is reserved for my stay. | Yes (Core) | Approved | None |
| 3 | INFRA-STORY-001 | AS A developer I WANT to run the application in a local Docker container SO THAT I can demonstrate the search and booking interfaces consistently. | No (Supporting) | Proposed — pending review | None |
| 4 | INFRA-STORY-002 | AS A developer I WANT SQLite data on a persistent Docker volume SO THAT replacing the application container does not lose reservation and availability data. | No (Supporting) | Proposed — pending review | INFRA-STORY-001 |
| 5 | INFRA-STORY-003 | AS A developer I WANT high-level operation outcomes logged without client identifiers or booking details SO THAT I can diagnose failures while protecting user privacy. | No (Supporting) | Proposed — pending review | INFRA-STORY-001 |
| 6 | OVERVIEW-STORY-001 | AS A local application user I WANT to inspect rooms and reservations SO THAT I can see who booked each stay. | No (Supporting) | Requested extension — not instructor-reviewed | AVAILABILITY-STORY-001, BOOKING-STORY-001, INFRA-STORY-001 |
| 7 | RESERVATION-FILTER-STORY-001 | AS A local application user I WANT to filter reservations by room SO THAT I can inspect its stays. | No (Supporting) | Owner-approved for implementation — Verified | OVERVIEW-STORY-001 |

**Implementation order note:** Establish the Docker test environment (AVAILABILITY-INFRA-001.4) first. Follow INFRA → BE → FE → E2E for applicable scenario work. Runtime acceptance checks exercise application behavior and require that behavior to exist. Business priority is distinct from implementation dependencies; this note does not claim a different historical execution order.

**Pareto rationale:**

The inventory includes two Core stories (primary business value: hotel search and book workflows) and five Supporting stories (deployment, persistence, diagnostics, room/reservation overview and room filtering).

Each Core story has independent business value:
- Search delivers standalone value by showing availability before booking.
- Booking delivers standalone value by allowing reservations without requiring a prior search; it validates availability against authoritative WriteRegistry data.

Supporting goals reference the existing Docker deployment, persistence and logging scenarios. The original bundles retain their historical documentation approval; the new supporting organization is proposed for review. Supporting requirements remain mandatory.

## Pareto Prioritization

**Revised inventory:** 7 stories, including the requested overview and reservation-filter extensions.

**Core:** 2 stories (28.6%).

**Supporting:** 5 stories.

**Ratio:** 2/7 = 28.6%.

This 28.6% Core ratio exceeds the course's approximate 20% target because the architecture defines only two essential user workflows (FR1: search, FR2: book). The three infrastructure Supporting stories represent operational requirements that were already present in the manual and agent bundles but now have explicit parent stories for organizational clarity. This reorganization adds no functionality, duplicate scenarios or new historical RED-GREEN cycles; it maps existing requirements to clearer documentation structure.

## Progress

- Core story bundles reviewed and approved: 2/2
- Supporting story documentation: 3 infrastructure bundles proposed, pending review;
  1 overview extension requested by the project owner, not instructor-reviewed.
- Requirements approval does not imply implementation completion.

### Bundle Documentation Status

| Story ID | Status |
|----------|--------|
| INFRA-STORY-001 | Proposed — pending review |
| INFRA-STORY-002 | Proposed — pending review |
| AVAILABILITY-STORY-001 | Approved |
| BOOKING-STORY-001 | Approved |
| INFRA-STORY-003 | Proposed — pending review |
| OVERVIEW-STORY-001 | Requested extension — not instructor-reviewed |

### Implementation Progress

| Story ID | Domain | INFRA | BE | FE | E2E |
|----------|--------|-------|----|----|-----|
| INFRA-STORY-001 | INFRA | Verified | N/A | N/A | N/A |
| INFRA-STORY-002 | INFRA | Verified | N/A | N/A | N/A |
| AVAILABILITY-STORY-001 | AVAILABILITY | Verified | Verified | Verified | Verified |
| BOOKING-STORY-001 | BOOKING | Verified | Verified | Verified | Verified |
| INFRA-STORY-003 | INFRA | Verified | N/A | N/A | N/A |
| OVERVIEW-STORY-001 | OVERVIEW | Verified (shared) | Verified | Verified | Verified |
| RESERVATION-FILTER-STORY-001 | OVERVIEW | Verified (shared) | Verified | Verified | Verified |

**Historical implementation evidence at commit 9eb8bf2 (per supplied verification):**
- Container suite: 36 passed, 6 skipped.
- Docker-dependent host tests: 6 passed, 0 skipped.
- AVAILABILITY-STORY-001 E2E and validation tests pass.
- BOOKING-STORY-001 implementation exists and tests pass at commit 9eb8bf2.
- Supporting INFRA stories reference existing AVAILABILITY-INFRA and BOOKING-INFRA scenarios.

## Sub-Story Inventory

All existing scenario IDs and tests are preserved from the manual (availability) and agent (booking) bundles.
This infrastructure reorganization references existing scenarios by their exact IDs; no duplicate scenarios are created.

### Infrastructure supporting stories (proposed)

| Story ID | Type | Parent | Status | Referenced scenario IDs |
|----------|------|--------|--------|-------------------------|
| INFRA-STORY-001 | INFRA | N/A | Proposed — pending review | AVAILABILITY-INFRA-001.1-S1, BOOKING-INFRA-001.1-S1, BOOKING-INFRA-001.1-S2 |
| INFRA-STORY-002 | INFRA | N/A | Proposed — pending review | AVAILABILITY-INFRA-001.2-S1, BOOKING-INFRA-001.2-S1 |
| INFRA-STORY-003 | INFRA | N/A | Proposed — pending review | AVAILABILITY-INFRA-001.3-S1, BOOKING-INFRA-001.3-S1, BOOKING-INFRA-001.3-S2 |

### Availability domain (manual bundle approved)

| Story ID | Type | Parent | Status | Scenario IDs | Test file path |
|----------|------|--------|--------|--------------|----------------|
| AVAILABILITY-FE-001.1 | FE | AVAILABILITY-STORY-001 | Approved | AVAILABILITY-FE-001.1-S1, AVAILABILITY-FE-001.1-S2 | tests/test_availability_fe.py |
| AVAILABILITY-BE-001.1 | BE | AVAILABILITY-STORY-001 | Approved | AVAILABILITY-BE-001.1-S1, AVAILABILITY-BE-001.1-S2 | tests/test_availability.py |
| AVAILABILITY-INFRA-001.1 | INFRA | AVAILABILITY-STORY-001 | Approved | AVAILABILITY-INFRA-001.1-S1 | tests/test_availability_infra.py |
| AVAILABILITY-INFRA-001.2 | INFRA | AVAILABILITY-STORY-001 | Approved | AVAILABILITY-INFRA-001.2-S1 | tests/test_availability_infra.py |
| AVAILABILITY-INFRA-001.3 | INFRA | AVAILABILITY-STORY-001 | Approved | AVAILABILITY-INFRA-001.3-S1 | tests/test_availability_infra.py |
| AVAILABILITY-INFRA-001.4 | INFRA | AVAILABILITY-STORY-001 | Existing shared prerequisite | AVAILABILITY-INFRA-001.4-S1 through S4 | Docker verification commands in availability.md |

### Booking domain (agent bundle approved)

| Story ID | Type | Parent | Status | Scenario IDs | Test file path |
|----------|------|--------|--------|--------------|----------------|
| BOOKING-FE-001.1 | FE | BOOKING-STORY-001 | Approved | BOOKING-FE-001.1-S1, BOOKING-FE-001.1-S2, BOOKING-FE-001.1-S3, BOOKING-FE-001.1-S4 | tests/test_booking.py |
| BOOKING-BE-001.1 | BE | BOOKING-STORY-001 | Approved | BOOKING-BE-001.1-S1, BOOKING-BE-001.1-S2, BOOKING-BE-001.1-S3, BOOKING-BE-001.1-S4, BOOKING-BE-001.1-S5 | tests/test_booking.py |
| BOOKING-INFRA-001.1 | INFRA | BOOKING-STORY-001 | Approved | BOOKING-INFRA-001.1-S1, BOOKING-INFRA-001.1-S2 | tests/test_booking_infra.py |
| BOOKING-INFRA-001.2 | INFRA | BOOKING-STORY-001 | Approved | BOOKING-INFRA-001.2-S1 | tests/test_booking_infra.py |
| BOOKING-INFRA-001.3 | INFRA | BOOKING-STORY-001 | Approved | BOOKING-INFRA-001.3-S1, BOOKING-INFRA-001.3-S2 | tests/test_booking_infra.py |

These supporting parents do not create new scenarios; they provide documentation organization for existing requirements.

## Resolved Requirements

- **Date boundary rule**: Resolved by user agreement. Arrival is inclusive, departure is exclusive. A new stay may start on the previous stay's departure date. See [availability.md](./availability.md#date-boundary-rule).

## Open Requirements

- No open requirements for the availability domain.

## Module 6 setup extensions

INFRA-STORY-001 additionally includes S1 (initial rooms, repeatable setup) and S2
(single-command local startup). Definitions, test mappings and implementation
commits are in [the infrastructure bundle](infrastructure.md#local-setup-extensions).
These are new setup behaviors beyond the earlier documentation-only reorganization.


## Local overview extension

[OVERVIEW-STORY-001](overview.md) adds three scenarios for room inventory,
reservation inspection and safe query failure. Unlike the earlier supporting
reorganization, this is newly requested functionality. The original 36 explicit
scenario IDs remain; the extension adds three, for 39 total. The original 11
sub-story IDs are unchanged. Test functions and shared-layer responsibilities are
mapped in the overview bundle. Implementation is complete when the current
checkout passes the recorded verification commands; instructor approval remains
separate from implementation status.


## Verification at e318abc

The following results refer to commit
`e318abc3b5bac0ac1914c4e62d71755a34031e19`, verified on 2026-12-02.
They are a recorded baseline, not a claim about future revisions.

- Full Ubuntu host suite: **48 passed, 0 skipped, 0 failed**. This includes
  all seven tests that start Docker containers.
- Ordinary Docker test container: **41 passed, 7 skipped, 0 failed**.
  The seven runtime tests require host Docker access; skips are not passes.
- [Application CI](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/actions/runs/46982583147): success.
- [Documentation build and Pages deployment](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/actions/runs/46982583011): success.
- A separate local HTTP demo verified search, booking, overlap rejection,
  adjacent stays, input validation, escaped client identifiers, read-only room
  and reservation views, CSS/navigation and exact data persistence after
  container replacement. Its script and logs remain outside the repository.

All six parent stories have implementation evidence. Documentation review
status is tracked separately above. OVERVIEW reuses the existing Docker
deployment; its layer responsibilities and test mappings are in
[the overview bundle](overview.md#layer-responsibilities-and-shared-infrastructure).
Use [the testing guide](../testing.md) to reproduce container and host checks.

### Overview development evidence

| Scenario | Observed initial failure | GREEN implementation commit |
|---|---|---|
| OVERVIEW-STORY-001-S1 | GET rooms returned 404 instead of 200 | `f5dd227` |
| OVERVIEW-STORY-001-S2 | GET reservations returned 404 instead of 200 | `41d65bc` |
| OVERVIEW-STORY-001-S3 | Query failure returned 500 instead of 503 | `37f95e6` |

The subsequent UI refactor is `e318abc`. These observed RED/GREEN results
apply to the overview scenarios. They do not establish test-first ordering
for earlier tests added against existing Booking behavior; see
[development process](../testing.md#development-process).


## Orchestrator implementation queue

The six existing parent stories are verified at the recorded baseline above.
The [reservation-filter story](reservation-filter.md) was owner-approved and
is now **Verified**. The orchestrator implementation loop completed on
2026-12-02 with all three scenarios GREEN and CI passing for each commit.
The inventory now has 42 explicit scenario IDs. The queue is empty.

See [orchestrator run log](../orchestrator/run-log.md) for RED/GREEN evidence,
commit SHAs, CI URLs, and test counts. See
[orchestrator README](../orchestrator/README.md) for dry-run and run usage.


## Verification at 83f6e77

The following results refer to commit
`83f6e777cb04be95f56369173c4a2ddfb2fc13fd`, verified on 2026-12-02.
They are a recorded baseline, not a claim about future revisions.

- Full Ubuntu host suite: **51 passed, 0 skipped, 0 failed**. This includes
  all nine tests that start Docker containers.
- Ordinary Docker test container: **44 passed, 7 skipped, 0 failed**.
  The seven runtime tests require host Docker access; skips are not passes.
- [Application CI](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/actions/runs/46992873211):
  success.

### Reservation-filter development evidence

| Scenario | Observed initial result | GREEN implementation commit |
|---|---|---|
| RESERVATION-FILTER-STORY-001-S1 | TypeError: unexpected keyword argument 'room' | `abf23e6` |
| RESERVATION-FILTER-STORY-001-S2 | AssertionError: B's reservation appeared in A-filtered response | `b4255d6` |
| RESERVATION-FILTER-STORY-001-S3 | Already GREEN (covered by S1+S2) | `83f6e77` |

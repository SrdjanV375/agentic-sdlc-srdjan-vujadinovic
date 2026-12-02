# Infrastructure — Supporting Stories

This bundle documents supporting parent stories for operational requirements.
These are mandatory for complete system delivery but represent enabling operational
value rather than direct business functionality.

Status: Proposed — pending review.

## INFRA-STORY-001 — Local Docker deployment

AS A developer
I WANT to run the application in a local Docker container
SO THAT I can demonstrate the search and booking interfaces consistently.

Priority: Supporting.

Architecture: [Chapter 7 — Planned Deployment](../architecture/07-deployment-view.md#planned-deployment-architecture),
[Chapter 7 — Docker Host](../architecture/07-deployment-view.md#docker-host).

## INFRA-STORY-002 — Persistence across container replacement

AS A developer
I WANT SQLite data on a persistent Docker volume
SO THAT replacing the application container does not lose reservation and availability data.

Priority: Supporting.

Architecture: [Chapter 7 — Docker Host](../architecture/07-deployment-view.md#docker-host),
[Chapter 8 — Configuration](../architecture/08-cross-cutting-concepts.md#configuration).

## INFRA-STORY-003 — Privacy-safe operational diagnostics

AS A developer
I WANT high-level operation outcomes logged without client identifiers or booking details
SO THAT I can diagnose failures while protecting user privacy.

Priority: Supporting.

Architecture: [Chapter 8 — Logging](../architecture/08-cross-cutting-concepts.md#logging),
[Chapter 8 — Error Handling](../architecture/08-cross-cutting-concepts.md#error-handling),
[Chapter 10 — Quality Scenarios](../architecture/10-quality-requirements.md#quality-scenarios).

## Infrastructure Applicability and Dependencies

- Deployment (INFRA-STORY-001) and persistent storage (INFRA-STORY-002) support both availability and booking workflows;
  they are shared infrastructure, not separate services per story.
- Monitoring uses the logging approach in Chapter 8 for both search and booking.
- No event broker is required. Synchronous projection notification occurs within the booking transaction.
- The Docker test environment supports verification of both availability and booking functionality.
- Implementation order: INFRA → BE → FE → original-story E2E verification.

## Acceptance Coverage

### INFRA-STORY-001 — Local Docker deployment

| Scenario | Source | Status |
|----------|--------|--------|
| AVAILABILITY-INFRA-001.1-S1 | [availability.md](./availability.md) | Verified |
| BOOKING-INFRA-001.1-S1 | [booking.md](./booking.md) | Verified |
| BOOKING-INFRA-001.1-S2 | [booking.md](./booking.md) | Verified |

### INFRA-STORY-002 — Persistence across container replacement

| Scenario | Source | Status |
|----------|--------|--------|
| AVAILABILITY-INFRA-001.2-S1 | [availability.md](./availability.md) | Verified |
| BOOKING-INFRA-001.2-S1 | [booking.md](./booking.md) | Verified |

### INFRA-STORY-003 — Privacy-safe operational diagnostics

| Scenario | Source | Status |
|----------|--------|--------|
| AVAILABILITY-INFRA-001.3-S1 | [availability.md](./availability.md) | Verified |
| BOOKING-INFRA-001.3-S1 | [booking.md](./booking.md) | Verified |
| BOOKING-INFRA-001.3-S2 | [booking.md](./booking.md) | Verified |

## Shared Test Environment

[AVAILABILITY-INFRA-001.4](./availability.md) defines the existing Docker build, dependency verification, test discovery and test execution scenarios S1–S4. These are command-based checks, not additional pytest functions or newly introduced scenarios. Their canonical definitions remain in availability.md.

## Verification Scope

The supplied verification report at commit 9eb8bf2 records 36 passing container tests and six skipped Docker-dependent tests; those six tests passed separately on the host. These results are referenced evidence, not a new run performed during this documentation reorganization.

Existing container/HTTP tests provide runtime integration evidence for deployment, booking and persistence. Diagnostics use the existing application-level and container logging tests. No separate frontend or new historical TDD cycle is introduced for the supporting parents.

## Traceability to Existing Tests

| Scenario ID | Test file path | Test function name |
|-------------|----------------|-------------------|
| AVAILABILITY-INFRA-001.1-S1 | tests/test_availability_infra.py | test_availability_infra_001_1_s1_reach_the_search_interface |
| AVAILABILITY-INFRA-001.2-S1 | tests/test_availability_infra.py | test_availability_infra_001_2_s1_reuse_stored_data_after_container_replace |
| AVAILABILITY-INFRA-001.3-S1 | tests/test_availability_infra.py | test_availability_infra_001_3_s1_failed_search_logs_safely_no_internals |
| AVAILABILITY-INFRA-001.3-S1 | tests/test_availability_infra.py | test_availability_infra_001_3_s1_container_logs_no_query_params_on_failure |
| BOOKING-INFRA-001.1-S1 | tests/test_booking_infra.py | test_booking_infra_001_1_s1_reach_the_booking_interface |
| BOOKING-INFRA-001.1-S2 | tests/test_booking_infra.py | test_booking_infra_001_1_s2_booking_via_docker_container |
| BOOKING-INFRA-001.2-S1 | tests/test_booking_infra.py | test_booking_infra_001_2_s1_reuse_stored_reservations |
| BOOKING-INFRA-001.3-S1 | tests/test_booking_infra.py | test_booking_infra_001_3_s1_successful_booking_logs_safely_no_details |
| BOOKING-INFRA-001.3-S2 | tests/test_booking_infra.py | test_booking_infra_001_3_s2_failed_booking_logs_safely_no_details |

## Historical Approval

The availability bundle (manual exercise) and booking bundle (agent-generated exercise) were approved for documentation in the respective Module 3 exercises.

The three supporting parent stories (INFRA-STORY-001, INFRA-STORY-002, INFRA-STORY-003) are newly proposed documentation organization. They reference existing scenarios from the manual and agent bundles without creating new requirements or claiming separate historical development.


## Local setup extensions

The supporting-story reorganization reused existing scenarios. The following
Module 6 extensions add the initial-data and single-command startup behavior.
They do not change the historical approval status of the original bundles.

### INFRA-STORY-001-S1 — Prepare initial rooms

**GIVEN** a fresh local deployment with a writable database path,
**WHEN** `python -m cqrs_booking.seed` is run,
**THEN** the schema and rooms A and B exist, without initial reservations.
Repeating the command preserves existing rooms, reservations and projection data.

Evidence: `tests/test_demo_setup.py`, functions
`test_infra_story_001_s1_seed_initial_rooms` and
`test_infra_story_001_s1_repeated_seed_preserves_data`.
Implementation: `src/cqrs_booking/seed.py`; commits `9170dff` and `4b92b6f`.

### INFRA-STORY-001-S2 — Start a usable local application

**GIVEN** a running Docker daemon, an available host port and an unused container name,
**WHEN** `bash start.sh` is executed,
**THEN** the image is built, a persistent volume is prepared, initial rooms are
seeded and the application starts. Once HTTP is ready, search returns A and B on
a fresh database and the booking form is reachable. Existing container names are
rejected rather than overwritten.

Evidence: `tests/test_startup.py`, function
`test_infra_story_001_s2_start_script_serves_seeded_application`.
Implementation: `start.sh`; commit `5ccad1e`.
See [deployment instructions](../running.md) and [test commands](../testing.md).

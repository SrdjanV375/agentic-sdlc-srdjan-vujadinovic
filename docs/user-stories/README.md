# CQRS Booking — Story Inventory

Seven existing parent stories are Verified at the recorded baseline.
The project owner has accepted an eighth story for implementation; it is
documented here with dependencies and scope but is Not implemented.
Review decisions are maintained in GitHub pull requests; this inventory describes
scope, dependencies and implementation coverage, not instructor approval.

## Prioritized Stories

| Priority | Story ID | Goal | Classification | Implementation | Dependencies | Bundle |
|---|---|---|---|---|---|---|
| 1 | AVAILABILITY-STORY-001 | Find rooms available for a stay | Core | Verified | Shared local Docker deployment | [Availability](availability.md) |
| 2 | BOOKING-STORY-001 | Reserve an available room | Core | Verified | Shared local Docker deployment | [Booking](booking.md) |
| 3 | INFRA-STORY-001 | Build, seed and run locally | Supporting | Verified | Docker host | [Infrastructure](infrastructure.md) |
| 4 | INFRA-STORY-002 | Preserve data across container replacement | Supporting | Verified | INFRA-STORY-001 | [Infrastructure](infrastructure.md) |
| 5 | INFRA-STORY-003 | Diagnose outcomes without logging booking details | Supporting | Verified | INFRA-STORY-001 | [Infrastructure](infrastructure.md) |
| 6 | OVERVIEW-STORY-001 | Inspect rooms and saved reservations | Supporting | Verified | AVAILABILITY-STORY-001, BOOKING-STORY-001, INFRA-STORY-001 | [Overview](overview.md) |
| 7 | RESERVATION-FILTER-STORY-001 | Filter reservations by room | Supporting | Verified | OVERVIEW-STORY-001 | [Reservation filter](reservation-filter.md) |
| 8 | CLIENT-RESERVATION-SEARCH-STORY-001 | Filter reservations by client identifier | Supporting | Draft | OVERVIEW-STORY-001, RESERVATION-FILTER-STORY-001 | [Client reservation search](client-reservation-search.md) |

Business priority is distinct from technical dependencies. Establish shared Docker
infrastructure first, then apply INFRA → BE → FE → E2E to applicable new work.
The table is not a claim about every historical development step.

## Pareto prioritization

The two Core stories provide the central user value: search and booking.
Booking can be used without a preceding search because it independently checks
availability. Supporting stories supply deployment, persistence, diagnostics and
inspection. Supporting does not mean optional for this project.

The actual Core ratio is **2/8 (25.0%)**. The approximate 20/80 principle guides
prioritization; it is not a measured business-value percentage. The small backlog
has not been padded with duplicate stories to force an exact ratio.

## Implementation Progress

| Story ID | Domain | INFRA | BE | FE | E2E |
|---|---|---|---|---|---|
| AVAILABILITY-STORY-001 | AVAILABILITY | Verified | Verified | Verified | Verified |
| BOOKING-STORY-001 | BOOKING | Verified | Verified | Verified | Verified |
| INFRA-STORY-001 | INFRA | Verified | N/A | N/A | N/A |
| INFRA-STORY-002 | INFRA | Verified | N/A | N/A | N/A |
| INFRA-STORY-003 | INFRA | Verified | N/A | N/A | N/A |
| OVERVIEW-STORY-001 | OVERVIEW | Verified (shared) | Verified | Verified | Verified |
| RESERVATION-FILTER-STORY-001 | OVERVIEW | Verified (shared) | Verified | Verified | Verified |
| CLIENT-RESERVATION-SEARCH-STORY-001 | OVERVIEW | Verified (shared) | Not implemented | Not implemented | Not implemented |

**Verified** refers to the scenario/test evidence, not grading or PR approval.
**Shared** means reuse of the existing Docker/database deployment.
**N/A** means no separate layer is needed for that operational story; deployment
and persistence still have real container/HTTP tests. E2E product tests use real
Flask routes, services and SQLite; browser automation is not implied.

## Domains and architecture

| Area | Components | Architecture |
|---|---|---|
| Availability | Query Service, ReadRegistry | [Components](../architecture/05-building-block-view.md#components) |
| Booking | Command Service, WriteRegistry, ReadRegistry | [Components](../architecture/05-building-block-view.md#components) |
| Infrastructure | Docker, SQLite, logging | [Deployment](../architecture/07-deployment-view.md), [cross-cutting concepts](../architecture/08-cross-cutting-concepts.md) |
| Overview and filtering | OverviewQueries, Flask routes and templates | [Overview queries](../architecture/05-building-block-view.md#local-overview-extension) |

## Sub-Story Inventory


The original Availability and Booking scenario IDs remain stable. Infrastructure
parents reference shared scenarios rather than duplicating their implementations.

### Shared infrastructure stories

| Story ID | Type | Parent | Status | Referenced scenario IDs |
|----------|------|--------|--------|-------------------------|
| INFRA-STORY-001 | INFRA | N/A | Verified | AVAILABILITY-INFRA-001.1-S1, BOOKING-INFRA-001.1-S1, BOOKING-INFRA-001.1-S2 |
| INFRA-STORY-002 | INFRA | N/A | Verified | AVAILABILITY-INFRA-001.2-S1, BOOKING-INFRA-001.2-S1 |
| INFRA-STORY-003 | INFRA | N/A | Verified | AVAILABILITY-INFRA-001.3-S1, BOOKING-INFRA-001.3-S1, BOOKING-INFRA-001.3-S2 |

### Availability domain

| Story ID | Type | Parent | Status | Scenario IDs | Test file path |
|----------|------|--------|--------|--------------|----------------|
| AVAILABILITY-FE-001.1 | FE | AVAILABILITY-STORY-001 | Verified | AVAILABILITY-FE-001.1-S1, AVAILABILITY-FE-001.1-S2 | tests/test_availability_fe.py |
| AVAILABILITY-BE-001.1 | BE | AVAILABILITY-STORY-001 | Verified | AVAILABILITY-BE-001.1-S1, AVAILABILITY-BE-001.1-S2 | tests/test_availability.py |
| AVAILABILITY-INFRA-001.1 | INFRA | AVAILABILITY-STORY-001 | Verified | AVAILABILITY-INFRA-001.1-S1 | tests/test_availability_infra.py |
| AVAILABILITY-INFRA-001.2 | INFRA | AVAILABILITY-STORY-001 | Verified | AVAILABILITY-INFRA-001.2-S1 | tests/test_availability_infra.py |
| AVAILABILITY-INFRA-001.3 | INFRA | AVAILABILITY-STORY-001 | Verified | AVAILABILITY-INFRA-001.3-S1 | tests/test_availability_infra.py |
| AVAILABILITY-INFRA-001.4 | INFRA | AVAILABILITY-STORY-001 | Existing shared prerequisite | AVAILABILITY-INFRA-001.4-S1 through S4 | Docker verification commands in availability.md |

### Booking domain

| Story ID | Type | Parent | Status | Scenario IDs | Test file path |
|----------|------|--------|--------|--------------|----------------|
| BOOKING-FE-001.1 | FE | BOOKING-STORY-001 | Verified | BOOKING-FE-001.1-S1, BOOKING-FE-001.1-S2, BOOKING-FE-001.1-S3, BOOKING-FE-001.1-S4 | tests/test_booking.py |
| BOOKING-BE-001.1 | BE | BOOKING-STORY-001 | Verified | BOOKING-BE-001.1-S1, BOOKING-BE-001.1-S2, BOOKING-BE-001.1-S3, BOOKING-BE-001.1-S4, BOOKING-BE-001.1-S5 | tests/test_booking.py |
| BOOKING-INFRA-001.1 | INFRA | BOOKING-STORY-001 | Verified | BOOKING-INFRA-001.1-S1, BOOKING-INFRA-001.1-S2 | tests/test_booking_infra.py |
| BOOKING-INFRA-001.2 | INFRA | BOOKING-STORY-001 | Verified | BOOKING-INFRA-001.2-S1 | tests/test_booking_infra.py |
| BOOKING-INFRA-001.3 | INFRA | BOOKING-STORY-001 | Verified | BOOKING-INFRA-001.3-S1, BOOKING-INFRA-001.3-S2 | tests/test_booking_infra.py |

These supporting parents do not create new scenarios; they provide documentation organization for existing requirements.


## Setup and overview extensions

The [infrastructure bundle](infrastructure.md#local-setup-extensions) adds initial
room seeding and one-command startup. The [overview](overview.md),
[reservation-filter](reservation-filter.md) and
[client-reservation-search](client-reservation-search.md) bundles add three scenarios each.
The inventory contains **45 documented scenario IDs** and **11 original sub-story
IDs**. Scenario counts are not pytest counts: a scenario may have multiple tests
or a documented command-based check, and shared scenarios are counted once.

## Orchestrator implementation queue

Queue: CLIENT-RESERVATION-SEARCH-STORY-001 (Draft).

All seven existing parent stories are Verified at the recorded baseline.
The project owner has accepted CLIENT-RESERVATION-SEARCH-STORY-001 for
implementation; instructor review is separate and must not block queue selection.
The orchestrator runs when the queue contains one or more unfinished, approved
stories. Stories must be accepted for implementation before being added to the queue.

See [usage](../orchestrator/README.md), [actual filter-story run](../orchestrator/run-log.md)
and [verification evidence](../evidence.md). Existing stories are not reimplemented
when the orchestrator finds an empty queue.

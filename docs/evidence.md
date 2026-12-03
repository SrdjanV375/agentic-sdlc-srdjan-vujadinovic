# Verification evidence

## Application baseline

The recorded full verification applies to application commit
`83f6e777cb04be95f56369173c4a2ddfb2fc13fd`. Documentation commit
`986d9393cf49f0769eabce76ebf80ccf68bafdb4` adds its run log without changing code.

| Execution | Passed | Skipped | Failed |
|---|---:|---:|---:|
| Ubuntu host, complete suite across two selections | 51 | 0 | 0 |
| Ordinary Docker test container | 44 | 7 | 0 |

The two host selections contained 42 and 9 tests. These are file-selection
counts, not a split into non-Docker/Docker tests: the 42-test selection includes
the Docker startup test, and the 9-test selection includes three application-level
logging checks. Seven tests in total need host Docker access. They pass on the
host and skip inside the ordinary test container. See [reproduction commands](testing.md).

- [Application CI for the baseline](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/actions/runs/46992873211)
- [CI for the run-log commit](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/actions/runs/46993714372)
- [Documentation deployment for that commit](https://github.com/SrdjanV375/agentic-sdlc-srdjan-vujadinovic/actions/runs/46993714392)

A later partial recheck passed 42 tests but its infrastructure invocation timed
out at 120 seconds. That incomplete attempt is not another full-suite pass and
does not replace the earlier complete baseline. Current CI/deployment status
belongs to the exact commit shown in GitHub Actions and `build-revision.txt`.

## Development evidence

The [orchestrator log](orchestrator/run-log.md) records real delegation to the
TDD/BDD and Git agents for RESERVATION-FILTER-STORY-001. S1 and S2 had observed
initial failures before implementation; S3 passed immediately because the earlier
scenarios already provided its behavior. No new RED cycle is claimed for S3.

Overview scenarios S1/S2/S3 likewise had recorded initial failures (404, 404 and
500 instead of the expected responses), followed by GREEN commits `f5dd227`,
`41d65bc` and `37f95e6`; `e318abc` contains the subsequent UI refactor.
Some earlier Booking tests were added against existing implementation. They are
regression evidence, not proof of historical test-first ordering. CI success
establishes the checks that ran, not the entire development sequence.

## Empty-queue checks

Separate supplied CLI transcripts show dry-run and normal invocation recognizing
the completed inventory and stopping without starting new implementation. These
observations establish the tested empty-queue case, not every possible invocation.
The first setup dry-run triggered a Kiro configuration migration; that filesystem
change was reviewed and must not be described as a clean read-only execution.

## Isolated stop check

A separate local fixture ran the actual orchestrator prompt at a controlled
verification boundary. The verifier returned exit code 1 for
`FIXTURE-STORY-001-S1`. The agent reported STOPPED, did not repair/retry it and did
not advance to `FIXTURE-STORY-002`. The fixture inventory remained unchanged.
The launcher confirmed unchanged production tracked/nonignored files, HEAD and
Git status. Kiro's own exit code 0 denotes a completed session, not a passing verifier.

Raw log supplied by the developer:
`~/module6-evidence/stop-check-20261202-234938/orchestrator.log`.
This is an isolated verification-boundary simulation with a simulated actor
outcome, not a production failure, a TDD RED cycle or an exhaustive guardrail test.
No application/config changes, commits or pushes were made by this check.

## Runtime demonstration

The separate local Docker demonstration verified search, booking, overlap
rejection, adjacent stays, invalid inputs, HTML escaping, read-only views,
CSS/navigation and unchanged stored rows after container replacement. Its private
script and raw logs are outside Git. The filter-story integration tests use real
Flask routes and isolated SQLite. They are not browser automation.

## Counts and review

The inventory contains seven parent stories and 42 distinct scenario IDs.
The test suite contains 51 tests at the baseline above. Shared scenarios and
command-based infrastructure checks explain why these counts differ.
Implementation verification, requirements scope and instructor review are separate;
current review decisions remain in GitHub pull requests.

## Release-audit corrections

Four regression tests extend existing scenario coverage rather than introducing
new story IDs. They cover connection cleanup (AVAILABILITY-INFRA-001.1-S1),
missing booking dates (BOOKING-BE-001.1-S4), technical failure before a transaction
starts (BOOKING-BE-001.1-S3), and WriteRegistry notification of ReadRegistry before
commit (BOOKING-BE-001.1-S1). The read-model notification uses the same SQLite
connection as the reservation write, so both remain atomic.

Each regression was observed failing against the preceding implementation before
its correction. The delivery script records separate RED/GREEN outputs, checked
commits and exact-SHA CI results outside the repository. Those new results must
not be confused with the historical 51-test baseline above. Current suite size
after these additions is 55 tests; use the current command output to establish
which tests actually ran, including the seven Docker-dependent cases.

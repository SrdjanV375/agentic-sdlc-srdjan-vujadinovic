# Testing and implementation evidence

## Application containers versus test containers

Normal application use needs only `cqrs-booking-app`. The commands below start
temporary verification containers from the `kata-tests` image; they do not add
permanent frontend, booking or database services. Host runtime tests can start
additional isolated application instances and remove their own resources after
the checks. Do not stop those containers while the suite is running.

## Container suite

From the repository root:

```bash
docker build -t kata-tests .
docker run --rm kata-tests pytest tests -v -ra --tb=short
```

Build before testing to include current source. For quick tests against working
files on Linux, bind the checkout into `/app`:

```bash
docker run --rm -v "$PWD:/app" -w /app kata-tests pytest tests -v -ra --tb=short
```

## Host runtime tests

The ordinary test container has no Docker daemon/CLI for starting sibling containers.
Run the runtime tests on a Linux host with Python 3.12, Bash and Docker:

```bash
python3 -m venv .venv-tests
.venv-tests/bin/python -m pip install -r requirements.txt requests
docker info
docker build -t kata-tests .
PYTHONPATH=src .venv-tests/bin/python -m pytest tests/test_availability_infra.py tests/test_booking_infra.py tests/test_startup.py -v -ra --tb=short
```

This includes seven tests that launch Docker containers, plus application-level
logging checks. Read skip reasons; unavailable Docker or `requests` means runtime
coverage has not been executed. Run sequentially because some infrastructure tests
use fixed ports. The startup test builds an image and creates temporary named
resources; cleanup removes its own containers and volumes.

To run the entire suite on that host:

```bash
PYTHONPATH=src .venv-tests/bin/python -m pytest tests -v -ra --tb=short
```

## Coverage map

| Area | Test files |
|---|---|
| Availability BE validation and query behavior | `tests/test_availability.py` |
| Availability HTML and complete workflow | `tests/test_availability_fe.py`, `tests/test_availability_e2e.py` |
| Booking BE, FE and original-story workflows | `tests/test_booking.py` |
| Docker, persistence and safe logging | `tests/test_availability_infra.py`, `tests/test_booking_infra.py` |
| Read-only room/reservation views, filtering and safe query failure | `tests/test_overview.py` |
| Initial rooms and repeatable setup | `tests/test_demo_setup.py` |
| Startup command and seeded HTTP application | `tests/test_startup.py` |
| Package import | `tests/test_smoke.py` |
| Availability connection cleanup | `tests/test_connection_lifecycle.py` |
| Missing booking dates, technical failure and read-model notification | `tests/test_booking_missing_dates.py`, `tests/test_booking_technical_failure.py`, `tests/test_read_registry_notification.py` |

Scenario IDs are embedded in test names/docstrings and mapped in the story bundles.
The original-story tests use Flask's HTTP test client, real services and SQLite;
they are application integration tests, not browser automation. Docker runtime
tests additionally exercise actual published HTTP ports.

## Development process

For new behavior, work one test at a time: write the test, observe its meaningful
failure, implement the minimum change, rerun it and regression tests, consider
refactoring, and commit a passing state before the next test. Use applicable
INFRA → BE → FE → original-story verification and retain scenario references.

A test that passes against existing implementation is regression evidence, not
proof of a new RED phase. Do not manufacture failures by breaking working code.
Passing CI establishes the checks that actually ran; it does not prove historical
test-first order or convert skipped runtime tests into passes.

Before a commit, inspect the diff and run configured pre-commit hooks. If a formatter
changes files, inspect and stage those changes and rerun checks. Do not disable hooks.
After pushing, check CI for the exact commit:

```bash
gh run list --branch feature/final-project --commit "$(git rev-parse HEAD)"
```

The application CI workflow currently runs the container suite. Host runtime checks
must be recorded separately. Test totals can change; report current output with
the commit, command and skip reasons instead of relying on an old count.

## Recorded results

See [verification evidence](evidence.md) for commit-specific results, Docker skip
explanations and the distinction between scenario counts and test counts.
A command timeout is an incomplete run, not a passing or failing test result.

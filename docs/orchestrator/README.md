# Story Orchestrator

The Kiro profile `.kiro/agents/story-orchestrator.json` loads the adjacent
`story-orchestrator-prompt.md`. It coordinates the existing TDD/BDD and Git agents;
it does not write application code or tests. It has read, shell and write tools,
so dry-run is an instructed operating mode, not an operating-system sandbox.

## Prerequisites

The recorded implementation run used Kiro CLI 3.8.0 on Ubuntu, an authenticated
Kiro account, Docker, Python 3.12, authenticated GitHub CLI and the repository's
test and pre-commit environments. See [testing](../testing.md) and
[documentation builds](../documentation.md). Kiro is not needed to run the app.
Run from the repository root. Inspect any CLI configuration migration separately;
do not silently stage generated backups.

## Dry-run

```bash
kiro-cli chat --no-interactive --trust-all-tools --agent story-orchestrator \
  "dry-run: show the ordered unfinished queue, dependencies and next scenarios; do not modify files or invoke children"
```

The agent reads the inventory and linked bundles. An empty queue stops without
setup or implementation. Dry-run must not write logs or change repository state.
The trust flag allows unattended tool execution; omit it for interactive approval.

## Live run

```bash
kiro-cli chat --agent story-orchestrator
```

Ask it to process accepted unfinished stories from the inventory and provide an
external evidence directory under `~/module6-evidence/`. New story plans must be
reviewed and committed first. The workflow remains specific to issue #13 and
branch `feature/final-project`; it is not a cross-project orchestration framework.

Story IDs, scenario counts and bundle paths are discovered from the inventory,
not fixed in the prompt. Business priority and verified dependencies select the
next story. Applicable layers run INFRA, BE, FE, then E2E; shared infrastructure
requires documented evidence. Each test cycle is delegated sequentially to the
TDD/BDD agent, independently checked, then committed/pushed by the Git agent on
GREEN. Exact-commit CI must succeed before the next cycle.

After full verification and a checked documentation commit, the inventory is
read again. The loop ends on an empty queue, blocked dependency or unexpected
failure. No PR, merge or review request is part of this workflow.

## Resume and evidence

Provide the same external evidence directory when resuming. Progress records
identify the active scenario, phase, test commands, commit and CI results. The
agent must reconcile records with Git and actual verification before continuing.
Uncommitted partial work is preserved and reported, not automatically discarded.

- [Historical reservation-filter run](run-log.md) records real child calls and
  RED/GREEN evidence. That run used the earlier feature-specific instructions.
- [Additional verification](../evidence.md#isolated-stop-check) describes a
  controlled failure-stop demonstration, not a product regression or TDD RED.
- Run 2 in the [run log](run-log.md) records the generalized orchestrator
  selecting and processing CLIENT-RESERVATION-SEARCH-STORY-001 through real
  TDD/BDD and Git child sessions. This demonstrates a new story, not every
  possible failure or resume path.
- Raw logs remain outside Git; append concise new evidence without rewriting
  earlier runs. Local `.bak`, `cd` and `gh` artifacts are not source deliverables.

# Story Orchestrator

The persistent Kiro profile in `.kiro/agents/story-orchestrator.json` loads
`story-orchestrator-prompt.md`. It coordinates TDD/BDD and Git child CLI sessions;
it does not implement application code or tests. The existing conversation is
not required. The profile has read, shell and write tools: it is **not a
read-only permission sandbox**. Dry-run is a read-only operating mode.

## Prerequisites

The recorded run used Kiro CLI 3.8.0 on Ubuntu, a signed-in Kiro account, Docker,
Python 3.12, repository test/pre-commit environments and authenticated GitHub CLI
with permission to push. See [tests](../testing.md) and
[documentation builds](../documentation.md) for environment setup. No Kiro account
is required merely to run the Flask application.

Clone the project branch and invoke from its repository root. Kiro may migrate
agent configuration on first load; inspect such changes separately from agent
work. A generated `.bak` is not a source file to commit automatically.

## Dry-run

```bash
kiro-cli chat --no-interactive --trust-all-tools --agent story-orchestrator \
  "dry-run: show completed stories and the ordered unfinished queue"
```

The completed inventory yields an empty queue. No implementation child should
be invoked. `--trust-all-tools` grants unattended tool execution; use an
interactive launch without that flag if you want to approve tool operations.

## Run

```bash
kiro-cli chat --agent story-orchestrator
```

The current profile is project-specific: issue #13 and branch
`feature/final-project`. Its instructions still describe the initial setup and
filter-story demonstration. Before applying it to another issue/branch or a
new story, review and adapt those instructions explicitly. This documentation
does not claim a fully generic branch-independent orchestration framework.

For an existing unfinished, accepted story, supply its ID, issue, branch and an
external evidence directory. Review the queue first. Completed stories must not
be reimplemented; an empty queue should stop without a setup commit. The recorded
empty-queue checks are described in [verification evidence](../evidence.md).

The demonstrated workflow delegates one test/cycle to `tdd-bdd-agent`, inspects
results, delegates checked GREEN commits to `git-agent` and verifies exact-SHA CI
before continuing. It marks the story complete only after verification. A failed
verification stops the loop and must not be hidden by skipping the story.

## Evidence and scope

- [Actual reservation-filter implementation run](run-log.md): real child
  invocations, initial test results, commits and CI links.
- [Additional verification](../evidence.md#isolated-stop-check): a controlled
  verification-boundary stop simulation; not a product TDD RED cycle.
- Raw transcripts stay outside Git; the committed run log is a readable summary.
- Existing local `.bak`, `cd` and `gh` artifacts were not committed or required
  for fresh-clone usage.

The agent does not create PRs or request instructor review in this workflow.
Final delivery is a separate Git operation after reviewing the complete project.

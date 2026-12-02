# Story Orchestrator

The story orchestrator coordinates sequential TDD and Git child agents for
issue #13 on `feature/final-project`. It delegates one scenario cycle at a
time, independently verifies results, and waits for CI on each commit before
proceeding to the next scenario.

## Configuration

The orchestrator is defined in `.kiro/agents/story-orchestrator.json` with its
prompt at `.kiro/agents/story-orchestrator-prompt.md`. Both files are committed
to the repository.

## Usage

### Dry-run

Print the implementation queue, completed stories, next story and its scenarios
without changing any file or invoking children:

```bash
kiro-cli chat --no-interactive --trust-all-tools --agent story-orchestrator \
  "dry-run: show completed stories and the ordered unfinished queue"
```

Expected output for a completed run: all stories Verified, empty queue.

### Run

Launch the full orchestration loop from the current state:

```bash
kiro-cli chat --no-interactive --trust-all-tools --agent story-orchestrator \
  "Continue the approved orchestration workflow for issue #13 on feature/final-project."
```

The orchestrator will:

1. Run preflight checks on the branch and working tree.
2. Delegate setup commit/push to `git-agent`.
3. Verify CI on the setup commit.
4. For each unimplemented scenario in dependency order, delegate one TDD cycle
   to `tdd-bdd-agent`, independently verify results, then delegate commit/push
   to `git-agent` and verify CI.
5. After all scenarios pass, update story status and documentation, then
   delegate a final docs commit/push to `git-agent`.
6. Run a dry-run CLI session to confirm the queue is empty.

The orchestrator stops on any unexpected failure without discarding files.

## Constraints

- Never creates branches, issues, PRs, review requests or merges.
- Never writes application code or application tests itself.
- Requires branch `feature/final-project`.
- Treats `cd`, `gh` and `story-orchestrator.json.bak` as untouched exceptions.
- Keeps raw child-agent logs outside the repository (in the evidence directory
  supplied at launch).

## Run log

[Run log for RESERVATION-FILTER-STORY-001](run-log.md) — actual RED/GREEN
outcomes, commit SHAs, CI URLs, test counts and final state.

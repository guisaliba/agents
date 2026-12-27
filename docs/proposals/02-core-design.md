# Core design: portable agentic setup

Status: proposal. This part names no harness, model, or company. The two
bindings are [the personal setup](03-personal-setup.md) and
[the work environment](04-work-environment.md).

## Idea

The architecture is **ports and adapters** (hexagonal architecture).

- The **core** says what must be true: policy, procedures, checks.
- A **port** is a need that the core names: "run an agent on a task", "read a live schema".
- An **adapter** connects one port to one real tool: Claude Code, Codex, a company harness, an MCP server.
- A **binding** is the reviewed list of adapters for one environment.

To change the harness, write a new adapter. The core does not change.

## Layers

| Layer | Content | Loaded | Limit |
| --- | --- | --- | --- |
| 1. Policy | Language, evidence rules, delivery rules, context rules | Always | 60 lines |
| 2. Repository facts | `AGENTS.md`: exact commands, edges, traps | Always, in that repository | 100 lines |
| 3. Procedures | Skills (`SKILL.md`) | On demand | 500 lines each |
| 4. Environment map | Need, tool, access, risk | On demand | One table |
| 5. Adapter | Harness-specific rules, model roles, hooks, permissions | The harness decides | As small as possible |
| 6. Checks | Verification harness, evals | Never loaded, executed | None |

The line limits of layers 1 and 2 are defaults, not measured values.

**Placement rule.** Put each rule in the lowest-cost place that works:

1. A sandbox, a permission, or a hook, when the rule must never break.
2. A type, a lint, or a test, when a program can check it.
3. A skill, when only some tasks need it.
4. Always-loaded text, when none of the others can hold it.

## Context model

| CPU concept | Equivalent for an agent | Where the comparison stops |
| --- | --- | --- |
| L1 capacity | Context window | A larger L1 never makes a result wrong. More context can. |
| Working set | What the current step needs | None. This is the best term for what you want to control. |
| Temporal locality | Keep the goal, the contract, and the failing output in the session | None |
| Spatial locality | Load a definition with its signature, callers, and test | None |
| Slower memory | Files, search, MCP, web | The cost is tokens and turns, not distance |
| Eviction | Compaction, a new session, or a subagent that ends | Not automatic for each line. It rewrites the history. |
| Cache hit | Provider prefix cache | A second, separate cache. It changes cost and latency, not the answer. |

The two caches ask for opposite actions. To remove noise, you change the
history. To keep the prefix cache, you do not change it. The solution is a
boundary:

- **In a task:** append only. Do not change the model, the tools, or the early instructions.
- **Between tasks:** start a new session, or compact.
- **For bulk output:** use a subagent. Its context ends with it.

### Policy text for context

```markdown
## Context
- Load the working set only: the goal, the contract, the definition, its callers, its test.
- Search for a symbol first, then read the lines around it. Do not read a full directory.
- Use a read-only scout when the search output is large and the answer is small.
- A scout returns `path:line` and the exact definition, not a summary. Open each cited line before you act on it.
- Send long command output to a file. Read the part that you need.
- One task, one session. Between tasks, write the open state to a file and start again.
```

## Verification and evals

Three loops. Each answers a different question.

| Loop | Question | Input | Verdict | Runs |
| --- | --- | --- | --- | --- |
| A. Verification harness | Is this change correct? | The working tree | Pass or fail, deterministic | On each change |
| B. Review eval | Does the reviewer find our bugs? | Past pull requests, with and without a bug | **Recall** and **noise** | When a review rule changes |
| C. Agent benchmark | Which model or setup works on our code? | Past bugs and refactors | Pass rate and cost | When a model, a harness, or the policy changes |

Build A first. C uses A as its grader, and B needs a history of known bugs.

### Loop A

- One command runs everything and returns an exit code.
- Order: format and types, unit tests, integration tests with golden fixtures, then the real surface (browser, CLI, HTTP, device).
- `AGENTS.md` names that command.

### Loop C: task format

```text
evals/tasks/<id>/
  task.toml        # base commit, kind (bug | refactor), source, check command, time and turn limits
  prompt.md        # what a user writes: behaviour, not the location of the bug
  check/           # hidden tests, copied in after the agent stops
  reference.patch  # the known solution
```

A task is valid only when all of these are true:

- The check fails on the base commit and passes with `reference.patch`, three times each.
- For a refactor: the behaviour tests pass before and after, and one structural check fails before and passes after.
- The prompt states everything that the check needs.
- A person approved it.

### Loop C: adapter contract

This is the only harness-specific part.

```text
<adapter> <workdir> <prompt.md> <outdir>
  <outdir>/result.json
    status:  finished | stopped | infrastructure
    model, harness version, seconds, turns
    tokens:  uncached input, cached input, output
```

- `stopped` means that the agent reached a turn or time limit, or gave no answer. It counts as a **failed trial**. If you discard it, the pass rate is too high.
- `infrastructure` means that the agent could not run (no login, no sandbox, provider error). Run the trial again.
- Each adapter converts its token counts to the same three fields, because harnesses count cached input differently.
- **Cost** is tokens times the list price of the model, from one price table in the repository. On a subscription this is a comparison unit, not a bill.

### Loop C: rules

- **Isolation.** Each trial gets a new repository with one commit, and a linked worktree of it when the harness needs one. No earlier Git history, no `evals/` directory, neutral names. The history contains the answer.
- **No lookup.** Block or log network access to the repository host when the repository is public.
- **Same conditions.** Same machine limits, same time limit, same tools.
- **Balance.** Include some refactors and some tasks where the correct action is a small change.
- **Read transcripts.** Read each failure before you trust the score. A task that all candidates fail is usually a broken task.
- **Decide before the run.** Write the decision rule first.

Default decision rule for 15 tasks and 3 trials (a task passes with 2 of 3):

- Change for quality when the candidate wins on the tasks where the two disagree, with p < 0.05 in the two-sided exact test (**McNemar test**). Examples: 6 to 0, 8 to 1, 10 to 2.
- Change for cost when the candidate loses no more than one task net and costs at least 20% less.
- In all other cases the result is "no detectable difference". Keep the current setup.

The cost rule is a judgment, not a statistical proof of equal quality.

### The factory: `repo-evals` skill

One portable skill builds the eval set for a repository:

1. **Inspect.** Find the check commands. If loop A is missing, stop and build it first.
2. **Mine.** List commits and pull requests that fix a bug and change a test. Add the incidents that the environment map can reach.
3. **Validate.** Run fail-before and pass-after for each candidate. A script does this, not the model.
4. **Label.** Write each prompt. A person approves it.
5. **Freeze.** Commit the set. Hold back a third as the holdout set when the set has 20 tasks or more.
6. **Baseline.** Run the current setup twice to measure the variation between equal runs.

On Claude Code, use `/eval-builder` for loop B. On other harnesses, the same
steps work with the reviewer of that harness: recall is the known bugs found in
more than half of the reviews, and noise is the comments per healthy pull request.

## Live context

The environment map is one table. Each row is a need, not a product.

```markdown
| Need | Tool | Access | Data class | Untrusted text? | Status |
| --- | --- | --- | --- | --- | --- |
| Database schema | | read-only | | | |
| Logs, traces, metrics | | read-only | | yes | |
| Tickets and specs | | read, comment | | yes | |
| Internal documentation | | read-only | | | |
| Code host and CI | | | | yes | |
| Incidents | | read-only | | yes | |
```

- **Map all, load few.** A tool that no task uses is noise.
- **Prefer a CLI** when both exist. It adds no tool list to the context ([Claude Code cost guide](https://code.claude.com/docs/en/costs)).
- **Prove each row.** Status is `verified` only after one real read-only call.
- **Read-only first.** A write needs its own approval.
- **Query small.** Ask for one trace or one time window, not a log dump.
- **Break the lethal trifecta.** Private data, untrusted text, and an external channel must not be together in one session ([source](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/)). Logs and tickets can contain text from an attacker, so handle them as untrusted text (inferred).

## Portability test

The design is portable when a second harness passes this **port drill**:

1. It loads the policy. Check: it states one rule that only the policy contains.
2. It runs one skill from the core with no edit to the skill.
3. It passes one benchmark task through its own adapter.

Until the drill passes, "agent-agnostic" is a hypothesis.

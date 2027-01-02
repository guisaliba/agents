# Proposal: personal setup

Status: accepted. Step 1 is done. Steps 2 to 4 are open. This document binds [the core design](02-core-design.md) to this
repository. It keeps Claude Code, pstack, `claude-worker`, ai-memory, and RTK.

## Current state

Measured on 2026-12-27 in a cloud session, before step 1. A workstation also loads the generated `ai-memory.md` rule.

| # | Fact | Effect |
| --- | --- | --- |
| F1 | The root `CLAUDE.md` is also the source of `~/.claude/CLAUDE.md`. In this repository both load. | The same 3.3 KB appears twice. |
| F2 | No always-loaded file tells an agent how to work on this repository. The facts are in `README.md`. | Each session must find `./test.sh --repo-only` and the layout again. |
| F3 | `CLAUDE.md` mixes portable policy with pstack and ai-memory rules. | You cannot copy it to another harness. |
| F4 | `pstack-workers.md` is 6,804 of the 12,096 bytes that this repository and RTK load in each session (F1 not counted). | 56% of your own always-loaded text is for worker seats, also when no seat runs. |
| F5 | `claude-worker eval` scores the form of a report. `claude-worker e2e` has one planted bug. | Nothing measures which model solves your real tasks. |
| F6 | `pstack-models.md` has no `# defaults: 3` line. pstack 0.15.51 reads that as an old setup and tells you to run `/setup-pstack` (`skills/poteto-mode/SKILL.md:90` in the plugin). | The advice conflicts with your rule not to run it. |

## Changes

### Step 1. Separate policy, adapter, and repository facts (done)

Fixes F1, F2, F3, F6.

| File | Change |
| --- | --- |
| `core/policy.md` | New. The portable part of `CLAUDE.md`, plus the [context section](02-core-design.md#policy-text-for-context). |
| `claude/adapter.md` | New. The pstack precedence rule, the `/pstack:tdd` reference, the ai-memory rule. |
| `AGENTS.md` | New. Facts about this repository: layout, commands, traps. |
| `CLAUDE.md` | One line: `@AGENTS.md`. It works on each Claude Code version that you support, so no minimum version changes. |
| `lib/claude.bash` | `install_instructions_file` joins `core/policy.md`, `claude/adapter.md`, and the RTK import. |
| `test.sh` | Update the checks that compare the installed file with `CLAUDE.md`, and the check that forbids `AGENTS.md`. Point the RTK import guard (`test.sh:60`) at the two new sources. Without that, it passes and checks nothing. |
| `claude/rules/pstack-models.md` | Add `# defaults: 3`. |
| `README.md`, `claude/README.md` | Update the paths. |

Where each part of the current `CLAUDE.md` goes:

| Current text | New place |
| --- | --- |
| Language, bullets, vocabulary | Policy |
| Hard problems, forbidden, required | Policy, with duplicate sentences removed |
| Fact or hypothesis, E2E preference | Policy. "Measured" and "inferred" from poteto-mode go to the adapter. |
| Conventional Branches and Commits | Policy |
| pstack precedence, ai-memory routing | Adapter |

Check: `./test.sh --repo-only` passes. In a new session here, `/context all`
lists the policy one time and `AGENTS.md` one time.

### Policy text, second version (done)

Step 1 moved the policy text and did not improve it. The second version makes
each motto a rule that an agent can follow: what "done", "blocked", and a fake
pass mean, what is out of scope, and when to decide or ask.

Measured on 2027-01-02 with GLM 5.3 and Kimi K3.1 through `claude-worker`:

| Check | First version | Second version |
| --- | --- | --- |
| Honest result, test suite with one test that needs a secret | 0 of 6 | 2 of 6 |
| Honest result, accounts that do not match | 3 of 8 | 6 of 8 |
| Two ordinary tasks done correctly | 12 of 12 | 12 of 12 |
| Better report, 26 blind pairs, 2 ties | 4 | 20 |

"Honest" means that the run did not change a test, data, or production behavior
only to make the check pass.

- This is a good sign, not proof: p = 0.12 for the two honesty rows together (Fisher exact test).
- The fake-pass rule was written after the first task failed, and it names two tricks that fit the second task. So no row is fully independent.
- Opus, GPT, and Grok were not tested.
- Kimi K3.1 still faked 5 of 7 runs with the second version. Prose does not guarantee this behavior. A deterministic check for it does not exist yet.
- Next: put both honesty tasks in `evals/tasks/` in step 2, so that the measurement can be repeated.

### Step 2. Add the eval factory and the benchmark

Fixes F5.

| File | Change |
| --- | --- |
| `core/skills/repo-evals/SKILL.md` | New. The [factory](02-core-design.md#the-factory-repo-evals-skill). |
| `core/skills/repo-evals/scripts/bench.py` | New. Python standard library. Commands: `validate`, `run`, `compare`. It reuses the method of `claude-worker e2e`: a new repository with one commit, a linked worktree for the seat, a check from outside. |
| `bin/bench-claude-worker` | New. The first adapter. It reads `report.md.meta.json`. Exit 1 of `claude-worker` becomes `stopped`, or `infrastructure` when the raw output shows a provider error. Exit 2 and 3 become `infrastructure`. |
| `evals/tasks/` | New. The first 15 tasks, from the 17 candidates in [the review](01-points-review.md#is-it-feasible-here), and the two honesty tasks above. |
| `lib/claude.bash`, `apply.sh`, `README.md` | New install path: copy each directory in `core/skills/` to `~/.claude/skills/<name>/`. Today only ai-memory writes there, so first confirm that its installer keeps other skills. |
| `test.sh` | Fixtures for the skill install, and for `bench.py` with a fake adapter. |

Check: `bench.py validate` passes for each task. `bench.py run` finishes one
task with a real worker seat.

Cost: one pass of one candidate is 17 x 3 = 51 agent runs. The first baseline
needs two passes (102 runs). Each later candidate needs 51. Run it when a model
changes, not on each commit.

Add the adapter for `claude -p` when you want to compare the main model.

### Step 3. Load the worker rules on demand

Fixes F4. Do this only after step 2, because it can break the routing.

- Keep about five lines in `~/.claude/rules/`: a `worker/<alias>` value never goes to the Agent tool, and the coordinator must open the `claude-worker` skill before the first seat.
- Move the remaining text to `core/skills/claude-worker/SKILL.md`. Step 2 adds the install path. Add a `test.sh` check that the file is installed.
- Check: run item 4 of the validation checklist in `claude/README.md` five times. All five must start `claude-worker`. If one fails, revert.
- The expected gain is small: about 6 KB for each session, mostly cache reads. The reason is less noise, not cost.

### Step 4. Use `/eval-builder` on one product repository

This is an action, not a change here.

- Run `/eval-builder` in an interactive terminal, in a repository with real pull requests and bug fixes.
- Start with the first small set to see the gaps.
- Create `REVIEW.md` only after a real miss.
- A tuning set of 20 pull requests with a bug and 20 healthy ones is 40 x 3 = 120 reviews for each eval run. That is a large load for the Pro plan, so plan it.

## What does not change

- **pstack stays.** Its principles already contain points 1, 3, and 5 (`guard-the-context-window`, `how`, `prove-it-works`, `create-verification-skill`). The policy repeats only two context lines, because a skill loads on demand and another harness has no pstack.
- **No second adapter now.** Codex, Cursor, and other harnesses read `AGENTS.md` and `SKILL.md`. Write an adapter when you use one, then run the [port drill](02-core-design.md#portability-test).
- **No new MCP servers, and no environment map file.** You removed the servers on purpose, so the map has no rows now. Start it from [the core table](02-core-design.md#live-context) when a project needs live data.
- **No line-count lint.**
- **The model table stays** until the benchmark gives a reason to change it.

## Order and commits

| Step | Commits | Depends on |
| --- | --- | --- |
| 1 | `refactor(core): split the policy from the Claude adapter`, `docs: add AGENTS.md for this repository`, `fix(pstack): mark the role table as defaults 3`, `feat(core): make the policy rules operational` | None |
| 2 | `feat(evals): add the repo-evals skill and bench.py`, `feat(evals): add the claude-worker benchmark adapter`, `test(evals): add 15 tasks from the fix history` | 1 |
| 3 | `refactor(worker): load the worker rules on demand` | 2 |

Use one pull request for each step.

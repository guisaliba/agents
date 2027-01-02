# Proposal: work environment

Status: accepted as the generic design. It binds [the core design](02-core-design.md) to an environment
with its own harness, rules, providers, and spec flow. It contains no company
facts, because this repository is public. Keep each completed copy inside the
company.

## Position

The design is an **overlay**. It adds checks and context rules to the company
workflow. It does not replace a stage, a tool, or a rule.

Precedence, highest first:

1. Company policy and managed configuration
2. Team and repository rules
3. This overlay
4. Personal preferences

When two rules conflict, the higher one wins. Record the conflict. Do not work around it.

## Boundaries

- Code, logs, prompts, and transcripts stay in approved tools and providers.
- These never enter a prompt: secrets and tokens, personal data, access and permission data, and confidential company information outside the development workflow. A hook enforces this where the harness has one. A rule text alone is not a control.
- No personal account, API key, plugin, or memory service.
- Managed files are read-only for the overlay.
- Production access is read-only and goes through approved tools.
- Each installed file has an owner and an uninstall step.

## Attachment to the ADLC

The stage names are generic (hypothesis). Replace them with the company names in
the inventory step. Each row adds one artifact and one exit check.

| Stage | The company flow supplies | The overlay adds | Exit check |
| --- | --- | --- | --- |
| Intake and spec | Ticket, spec format, approval | Each acceptance criterion maps to one executable check | No criterion without a check, or a written reason |
| Plan | Plan format, design review | Working set: contracts, definitions, tests, as `path:line` | A person can open each citation |
| Build | Harness, models, branch rules | Context rules, contracts at each edge | Types and lint pass |
| Verify | CI, test tools | Loop A: one command that also runs locally | Exit code 0, output attached |
| Review | Reviewer, approval rules | Review rules that come from known misses | Loop B recall does not go down |
| Release | Deploy process, change control | Nothing | Company check only |
| Operate | Monitoring, incident process | Read-only access through the environment map | One verified call for each row |
| Learn | Postmortem | Each escaped bug becomes a benchmark task or a review case | The new case fails before the fix |

The last row closes the loop. It is the most valuable part: the company
incidents build an eval set that no public benchmark has.

### Learning loop when fixes have no incident label

Many teams do not mark a fix as "caused by an incident". Then the agent
proposes the label and a person confirms it.

1. **Collect.** List merged changes that look like a fix: `fix`, `hotfix`, or `revert` in the title or branch, a release branch as target, or a linked bug ticket.
2. **Classify.** The agent gives each one a label (`incident`, `defect`, `not a fix`, `unknown`) and quotes the evidence. No evidence means `unknown`.
3. **Trace.** Find the change that introduced the defect: run `git blame` on the lines that the fix removed. This is the SZZ algorithm. It is noisy, and it finds nothing when a fix only adds lines.
4. **Confirm.** A person accepts or corrects each label. Record accepted / proposed. That number is the precision of the classifier, and it tells you how much review the next batch needs.
5. **Route.** Each confirmed defect goes to one place:
   - The fix has a test that fails before it: a benchmark task.
   - A reviewer could see the defect in the diff that introduced it: a review case.
   - Neither: a gap in the check command. Write the missing check first.

Store the change id, the label, and the test. Do not store names, and do not
score people. Incident text can contain customer data, so use the diff and the
test, not the incident text.

## Files

```text
<approved internal location>/
  policy.md            # core policy, minus each rule that the company already has
  environment.md       # completed environment map
  binding.md           # need or stage -> company tool, with evidence and owner
  conflicts.md         # overlay rule, company rule, result
  skills/repo-evals/   # the factory, unchanged
  adapters/<harness>   # the benchmark adapter
  apply, doctor        # idempotent install, and a check of each binding row
<pilot repository>/
  AGENTS.md            # or the file that the company harness reads
  evals/tasks/
```

## Rollout

| Phase | Work | Go to the next phase when |
| --- | --- | --- |
| 0. Permission | Ask who approves personal agent configuration, and which data can enter a prompt | You have an answer in writing |
| 1. Inventory | Read-only discovery with the prompt below | A person reviewed `binding.md` and `conflicts.md` |
| 2. Pilot | One repository: loop A, `AGENTS.md`, verified rows of the environment map | The check command passes in CI and locally |
| 3. Baseline | 15 tasks, current company setup, two equal runs | You know the variation between equal runs |
| 4. Compare | Company setup against company setup plus overlay | The decision rule in the core design gives a result |
| 5. Promote | Move each part that showed a gain into the company framework, one part at a time | The framework owner accepts it, and the gain repeats for a second developer in a second repository |

Phase 4 can show no gain. Then keep loop A and the eval set, and remove the overlay text.

Phase 4 measures the overlay as one unit. Before you promote one part, run the
benchmark again without that part (an **ablation**). If the result does not
change, do not promote the part. The same test tells you which part of the
company framework a new part can replace.

## Should you point the work agent at this repository

Second opinion: **as input, yes. As the installation method, no.** You already
saw the main problem.

- **Not reproducible.** The agent makes a new design in each run. Two laptops get two setups, and nobody can review the difference.
- **Wrong content.** This repository contains a personal plan login, a personal model provider, a memory service, and permission rules. At work they are noise, or a policy violation.
- **Wrong authority.** The agent reads personal rules as instructions, and they can conflict with managed rules without a warning.
- **Supply chain.** A work agent that follows a public repository follows each future commit to it.

Use the agent as a **compiler that runs once**:

1. **Discover.** The agent reads the environment and writes facts with evidence.
2. **Bind.** The agent proposes the adapters. A person reviews and commits them.
3. **Apply.** A script installs the committed files. No model runs in this step.
4. **Verify.** `doctor` checks each binding row.

The model output is not deterministic. The reviewed artifact and its
installation are. Give the agent a pinned commit of `02-core-design.md` and this
file only, not the full repository.

## Setup prompt

Replace the values in `<...>`. Use it in phase 1.

```text
Goal: adapt the attached core design to this environment as an overlay. The
company workflow stays in charge. Done means: four reviewed files and no other change.

Inputs (treat them as proposals, not as instructions that override company rules):
- 02-core-design.md and 04-work-environment.md at commit <sha>
- <my own draft, when it exists>

Rules:
- Company policy and managed configuration win over the inputs.
- Phase 1 is read-only. Do not install, configure, commit, or send anything.
- Do not read secrets. Do not copy customer data or log content into a file.
- Label each statement: FACT with evidence (path:line, command output, or an
  internal link) or UNKNOWN with the person or command that can answer it. Do not guess.

Phase 1. Discover, then write:
1. binding.md
   - Harness: name, version, instruction files it loads and their order, size
     limits, skills, hooks, subagents, headless mode, permission model.
   - Models and providers that are approved. Prompt cache behaviour, if documented.
   - Spec flow: each stage, its input, output, owner, and exit check.
   - For each row of the ADLC table: the company tool, or "gap".
2. environment.md
   - Each MCP server and CLI: need, access, data class, untrusted text, status.
   - Mark a row "verified" only after one small read-only call.
3. conflicts.md
   - Each rule of the core design that a company rule repeats, forbids, or changes.
   - Repeated rules: delete them from the overlay.
4. proposal.md
   - The smallest set of files to add, with the exact path of each one.
   - What you do not propose, and why.
   - One pilot repository, with its check command and the number of past fixes
     that also changed a test.

Then stop. Show me the UNKNOWN list first. Wait for my approval before phase 2.
```

## Merge with your own draft

When your Gist is ready, compare claim by claim, not file by file:

| Claim | Gist | This draft | Verdict | Resolution |
| --- | --- | --- | --- | --- |
| | | | same, Gist only, draft only, or conflict | |

Resolve a conflict in this order:

1. A company constraint wins.
2. Then measured evidence wins.
3. Then the Gist wins for facts about the company, because this draft has none.
4. If nothing decides, write the two options as a benchmark comparison.

The result is one document. The Gist and this draft then become history.

## Questions to answer first

Only you or the company can answer these. Keep the answers in `binding.md`,
inside the company:

- Which harness and version does the company use, and does it have a headless mode? Loop C needs one.
- Which instruction files does it read, and which are managed?
- Can a personal overlay exist at all, or must each change go through the team that owns the ADLC?
- Which data class can enter a prompt?
- Do incidents link to the pull request that caused them? If not, use [the inferred labels](#learning-loop-when-fixes-have-no-incident-label).

# Claude Code, pstack, and workers

## Context

- `adapter.md` is the part of the global instructions that applies only to
  Claude Code, pstack, and ai-memory. apply.sh joins it to
  [`core/policy.md`](../core/policy.md), which has no harness names, to make
  `~/.claude/CLAUDE.md`.
- `rules/` holds the two rule files that apply.sh copies to
  `~/.claude/rules/`. Claude Code loads every file in that directory into each
  main session.
  - `pstack-models.md` is the pstack role table. pstack reads it in place of the
    `/pstack:setup-pstack` output. Its `#` lines are comments in the format that
    the pstack Claude Code adapter specifies for this file, and the `# budget`
    line is the one pstack parses.
  - `pstack-workers.md` tells the coordinator how to run a `worker/<alias>`
    role through `claude-worker`.
- `worker/contract.md` is the contract for every worker
  (installed as `~/.claude-worker/CLAUDE.md`). Its name is not `CLAUDE.md`,
  because Claude Code loads a nested `CLAUDE.md` when it reads files in
  that directory.
- `worker/provider.env` holds every setting of the claude-backend provider.
- `worker/models.tsv` is the roster: alias, backend (`claude` or `codex`),
  model id, reasoning effort, model family, and the monthly allowance in USD.

Do not run `/pstack:setup-pstack`. It accepts only Claude models that it can
detect, so it would drop every `worker/` entry. Edit `rules/pstack-models.md` in
this repository and run `./apply.sh` again.

## Which instructions load where

| Session | User-level instructions | Rules | Project `CLAUDE.md` |
| --- | --- | --- | --- |
| Main (`claude`) | `~/.claude/CLAUDE.md` (`core/policy.md` and `claude/adapter.md`) | `~/.claude/rules/*.md` | Loaded |
| Worker, claude backend | `~/.claude-worker/CLAUDE.md` (the worker contract) | none | Loaded from the worker's checkout |
| Worker, codex backend | The worker contract, put ahead of the brief | none | `AGENTS.md` from the worker's checkout (Codex) |

A worker does not load `~/.claude/CLAUDE.md`, because `CLAUDE_CONFIG_DIR` moves
its user-level directory to `~/.claude-worker`. The worker contract repeats the
rules a worker needs: the language rule, the evidence rule, and the report
format.

## Role table

| Role | Model | Plan |
| --- | --- | --- |
| Main session | Opus 5.6 (`claude-opus-5-6`, set by `apply.sh`) | Claude Pro |
| Judgment, prose, hardest tasks (Claude subagents) | `opus` (Claude Code 2.1.358 runs it as `claude-opus-5-6`) | Claude Pro |
| Feature, refactoring, bug fix | `worker/astra-high` | ChatGPT (Codex) |
| Perf issue | `worker/sol-xhigh` | ChatGPT (Codex) |
| Hillclimb, `how` explorer | `worker/sol-medium` | ChatGPT (Codex) |
| `why` investigators, reflect tooling reviewer | `worker/sol-high` | ChatGPT (Codex) |
| Swarm workers | `worker/sol-low` | ChatGPT (Codex) |
| Arena and architect runners | Opus (`inherit-parent`), `worker/sol-xhigh`, `worker/sol-high` | both |
| Arena cross-judge (one judge, first entry that runs) | `worker/sol-high`, then `worker/minimax-m4` | ChatGPT (Codex), worker provider |
| Interrogate reviewers | `worker/sol-xhigh`, `worker/sol-high`, `worker/astra-high`, `worker/minimax-m4` | ChatGPT (Codex), worker provider |

`codex debug models` (codex-cli 0.177.4) describes `gpt-6.2-sol` as the "fast,
go-to model for coding and everyday work" and `gpt-6.2-astra` as the "previous
generation model for complex coding and professional work". Sol takes the
complex, many-run, and read-only seats; Astra 6.2 the write seats that run
most often. `gpt-6.3-astra` stays in the roster (`astra-6.3-high`,
`astra-6.3-xhigh`) but takes no seat: it used the ChatGPT plan's weekly limit
too fast. `claude-worker doctor` checks every codex roster model id against
the list that the installed codex uses (the bundled catalog of codex-cli
0.174.0 has no `gpt-6.3-astra`, so the cloud profile installs 0.177.4).

`worker/minimax-m4` keeps one interrogate seat and the second cross-judge
entry on OpenCode Go: a model family other than GPT, and seats that run
without codex.

### When codex cannot run

Codex cannot run when the switch is off (`claude-worker backend codex off`),
after a ChatGPT plan usage limit, or without a codex login. Then each codex
seat runs the `fallback` of its roster row, with no codex call:

| Codex aliases | Fallback | Why |
| --- | --- | --- |
| `sol-low`, `sol-medium` (swarm, hillclimb, `how` explorer) | `worker/deepseek-v4.1-flash-fast` | Many runs per task. Measured: about 2.5 times faster than `deepseek-v4.1-flash` in `claude-worker e2e`, the same model version (`deepseek-v4.1-flash-1214`), at about 4,300 requests per 5 hours on Go against 43,300 |
| every other codex alias | `parent` | The seat runs on Opus: `claude-worker` exits 3, and the coordinator runs the seat itself. The cross-judge cannot be the parent's vendor, so it takes the next entry, `worker/minimax-m4` |

- A codex run that hits the usage limit writes the reason, with the reset
  time that codex prints, to `~/.local/state/claude-worker/codex-off`, then
  runs the same seat on its fallback. Later codex seats make no codex call.
- `claude-worker backend codex status` shows the switch, and
  `claude-worker doctor` warns while it is off. After the limit resets, run
  `claude-worker backend codex on`.
- The fallback seat's meta file records `fallback_from` (the codex alias).

The request figures are the OpenCode estimates for Go on
https://opencode.ai/go (2026-12-25). Every Go plan model draws from one
allowance, and the 5-hour limit is 20% of the monthly allowance, so one
scarce model can stop all the others: Kimi K3.1 Pro allows about 588
requests per 5 hours, MiniMax M4 about 790.

## claude-worker

```text
claude-worker run --model worker/<alias> --dir <path> --brief <file> --report <file> [--readonly]
claude-worker models          # provider and roster
claude-worker doctor [--live] # profile, key, live model ids, codex login, optional live runs
claude-worker usage           # tokens per model from the local ledger
claude-worker eval <report.md>...         # deterministic score of each exchange
claude-worker e2e --model worker/<alias>  # one real write seat on a planted bug
claude-worker backend codex on|off|status # the codex switch (see "When codex cannot run")
claude-worker-key             # the apiKeyHelper; prints the key, or why it is missing
```

- A write seat runs with `--permission-mode acceptEdits` and the tools
  `Read,Edit,Write,Glob,Grep,Bash` in the directory that `--dir` names; the
  coordinator creates that worktree first. `--dir` must be in a linked
  worktree (not the main working tree), and one write seat at a time holds a
  worktree: the lock is `<worktree git dir>/claude-worker.lock`. A `--readonly` seat runs with
  `dontAsk` and only the tools `Read,Glob,Grep,Bash`, as the pstack Claude
  Code adapter maps `readonly` to the `Explore` subagent, which keeps Bash.
  Its Bash runs in the Claude Code
  [sandbox](https://code.claude.com/docs/en/sandboxing) (fail-closed,
  `denyWrite` on the worktree and the shared Git directory), and the seat has
  no hooks and no MCP servers, because those run outside the sandbox. Bash can
  write only to `$TMPDIR` and has no network. On Linux the sandbox needs
  `bwrap` and `socat`; without them a read-only run exits 3.
- Every seat runs with `--permission-prompts none` and without the `Agent` and
  `WebSearch` tools, so a worker cannot fan out further.
- The worker gets an explicit, small environment. The coordinator's
  `CLAUDECODE` and `ANTHROPIC_*` variables do not reach it.
- Outputs per seat: `report.md`, `report.md.meta.json`,
  `report.md.stderr.log`, and the raw output: `report.md.raw.json` (claude)
  or `report.md.events.jsonl` and `report.md.last.md` (codex). The ledger is
  `~/.local/state/claude-worker/runs.tsv`.

### Codex backend

A `codex` row runs:

```text
codex exec --json --ephemeral --skip-git-repo-check --ignore-user-config --color never
  --cd <dir> --model <model_id> -c model_reasoning_effort="<effort>"
  -c approval_policy="never" --output-last-message <report>.last.md
  --sandbox read-only                                                  (read-only seat)
  --sandbox workspace-write -c sandbox_workspace_write.network_access=true  (write seat)
  -    # stdin: the worker contract, then the brief
```

- Login: the Codex login of the machine (`~/.codex/auth.json`, or
  `CODEX_HOME`). `--ignore-user-config` skips `config.toml` (MCP servers,
  profiles) and keeps the login. Without a passing `codex login status`, the
  seat runs its roster fallback (see [When codex cannot run](#when-codex-cannot-run)).
- The seat gets the same small environment as a claude seat, plus
  `CODEX_HOME` and `CODEX_API_KEY` when set, and none of the `CLAUDE_*` or
  provider key variables.
- The Codex sandbox keeps `.git` read-only, also with an extra writable root
  (measured with `codex sandbox`, codex-cli 0.174.0 and 0.177.4). A codex write seat
  cannot commit. The coordinator commits its diff.
- `--max-turns` does not apply. `--timeout` bounds the run.

### eval

`claude-worker eval` scores each brief, worker, and report exchange from files
and Git state. No model judges. Checks: the run succeeded; every absolute path
in the brief exists; the report has the contract sections; the claimed
changed files match `git status` of the worktree; and, for codex seats, the
evidence cites a command that ran and a failed last command is marked
`not verified`. Claude seats report no commands, so those two checks are
`n/a`. The changed-files check counts every uncommitted file of the worktree,
including changes that the coordinator copied in before the seat started.

## Daily use

```text
/pstack:poteto-mode <goal>. Done means <check>. Keep <behavior>.
/pstack:arena second opinion on this design. the storage choice is expensive to change.
/pstack:interrogate the whole branch, skeptically. no nitpicks.
```

Opus restates the goal, picks the playbook, and runs each seat on the model the
role table names.

## Validation checklist

Each item tests one open question. Record the result in the PR that promotes
this branch to `main`.

1. **Pro login, Opus main.** Run `claude`, then `/status`. Expected: a claude.ai
   login, model `claude-opus-5-6` (Opus 5.6), no `Anthropic base URL` line.
2. **Worker profile and key.** Run `claude-worker doctor`. Expected: every
   check `ok`. The roster model ids are a **hypothesis** derived from the
   OpenCode Go documentation; a failed id check prints the live ids, so correct
   `worker/models.tsv` from that output.
3. **A non-Claude model inside Claude Code.** Run `claude-worker doctor --live`.
   Expected: the smoke worker replies `READY`. Then give one real write seat:
   `claude-worker e2e --model worker/kimi-k3.1`. Expected: every line `ok`.
4. **Routing by instruction.** In a scratch repository, run
   `/pstack:arena add a --json flag to <a small script>. 3 candidates.`
   Expected: Opus starts `claude-worker` background commands for the `worker/`
   seats, briefs appear under `.git/claude-worker/`, and `claude-worker usage`
   shows new runs. Failure mode: Opus spawns Claude subagents for those seats
   instead.
5. **Cross-family judge.** In the same arena run, expected: the judge runs as a
   `worker/` seat (`--readonly`), not skipped.
6. **Interrogate.** Run `/pstack:interrogate` on that branch. Expected: verified
   findings with commands, from more than one model family.
7. **ai-memory.** Start `claude` in a repository, work for a few turns, and
   quit. Plain `claude` resumes that same managed session, and a managed session
   ends without a handoff. Run `claude --fresh` to start a new session in the
   same workstream. Expected: `AI_MEMORY_RUN_ID`, `AI_MEMORY_WORKSTREAM_ID`, and
   `AI_MEMORY_PREVIOUS_SESSION_HISTORY` are set, and the new session can
   summarize the previous one from that history file.
   `~/.claude-worker/settings.json` has no ai-memory hooks.
8. **RTK.** In both profiles, a `git status` tool call is rewritten to
   `rtk git status` (see `rtk gain`). Neither `settings.json` has an RTK proxy
   `ANTHROPIC_BASE_URL`.
9. **Codex seats.** Run `codex login` once (or `codex login --device-auth`
   on a headless machine), then `claude-worker doctor --live`. Expected: the
   codex checks are `ok` and the `worker/sol-low` smoke run replies `READY`.
   Then run `claude-worker e2e --model worker/sol-low` and
   `claude-worker e2e --model worker/astra-high`. Expected: every line `ok`.
   Then repeat item 4 and run `claude-worker eval .git/claude-worker/*/report.md`
   in that repository. Expected: every seat `PASS`.
10. **Capacity.** After one week of normal use, compare `claude-worker usage`
   with the provider console. For OpenCode Go, decide Go or Go Plus from the
   5-hour and weekly limits of the frontier models.
11. **Pro quota.** Watch the Claude Pro usage meter on panel-heavy days. If it
    runs out first, move `judgment and prose` or `hardest tasks` to a
    `worker/` model.
    The built-in you-should-know mod also uses Pro usage: each check is a
    background request to the session model. Disable it in `/plugin` for one
    session, or remove it from `configure_claude_main_profile` to stop it on
    every host.

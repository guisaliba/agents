# pstack roles on claude-worker

This rule extends the pstack Claude Code adapter
(`<pstack>/docs/harness/claude-code.md`). It replaces the adapter row that says
"a non-Claude slug: omit `model`" for every value that starts with `worker/`. All
other adapter rows stay in force.

## Why this rule exists

The main session runs Opus on the Claude Pro plan. Claude Code subagents can
only run Claude models on that same plan. A `worker/<alias>` role value
therefore runs as a separate headless process through `claude-worker`. The
roster gives each alias one backend:

- `claude`: headless Claude Code on the worker model provider and its API key,
  with a separate configuration directory (`~/.claude-worker`).
- `codex`: `codex exec` on the Codex login of this machine (ChatGPT plan), with
  the model and reasoning effort that the roster names.

A worker never touches the Pro login.

## Which values route to a worker

- A role value `worker/<alias>` routes to `claude-worker`. `claude-worker models`
  prints the provider, and for each alias the backend, the model id, the
  reasoning effort, and the model family.
- A Claude value (`opus xhigh`, `sonnet high`, `inherit-parent`, `auto`) uses
  the Agent tool as the adapter says. Nothing changes for those.
- Model family for pstack family rules (the arena cross-judge must come from a
  family other than the parent's): the main session is family `claude`. A
  `worker/<alias>` value has the family that `claude-worker models` prints.
- The `/setup-pstack` budget and the reasoning-level adjustments do not apply to
  `worker/` values. Use the value as written. Never append an effort token to it.

## How to run a worker seat

Do this in place of one Agent tool call.

1. **Location.** A writing seat (implementation, arena runner, architect runner,
   interrogate adversary, swarm worker that edits) gets its own linked Git
   worktree, for example
   `git worktree add <repository>-worktrees/<role>-<n> <base-ref>`. Copy
   uncommitted changes into it when the skill says so, then commit them in the
   worktree before the launch. The name is free.
   `claude-worker run` enforces the isolation: without `--readonly` it exits 2
   when `--dir` is the main working tree, is outside Git, or is a worktree in
   which another write seat runs. A read-only seat (arena
   cross-judge, how explorer, why investigator) runs in the checkout it reads.

   **MicroVM isolation of claude write seats.** When Docker Sandboxes (`sbx`)
   works on the host, `claude-worker run` puts each write seat of the claude
   backend in its own microVM in clone mode, and brings the result back into
   the worktree: the commits that the worker made stay commits, and its other
   edits are uncommitted, as in a host run. A codex seat always runs in the
   Codex sandbox instead. You launch the seat the same way. The clone holds
   only committed files, so before the launch the worktree must be clean and
   hold no ignored files (installed dependencies, build output); either case
   exits 2. Use a fresh worktree and tell the worker to install or build what
   it needs.
2. **Brief.** Write the brief to a file under
   `$(git rev-parse --path-format=absolute --git-common-dir)/claude-worker/<utc-timestamp>-<role>-<n>/brief.md`.
   That directory is inside `.git`, so a brief is never committed. The brief
   holds everything the Agent tool prompt would hold: the user's goal in your own
   words, the scope, the success criteria, the exact instructions the calling
   skill gives that role, and absolute paths for every file the worker must
   read. A worker has no access to this conversation. Where pstack says to pass
   a file (for example the arena `references/runner-prompt.md`, or the
   `poteto-mode` SKILL.md that a `poteto-agent` reads first), give its absolute
   path. For a write seat, paste the content of each such file outside the
   repository into the brief as well: a write seat in a microVM sees only its
   repository clone, not the absolute paths of the host. Never put a secret in
   a brief.
3. **Launch.** Run one Bash command per seat with `run_in_background: true`, all
   seats of one panel in the same message:

   ```bash
   claude-worker run --model worker/<alias> --dir <worktree-or-checkout> \
     --brief <brief.md> --report <same-directory>/report.md [--readonly]
   ```

   Add `--readonly` for a read-only seat. Its brief says "do not edit files".
   `claude-worker` enforces it: the seat has no edit tools, no hooks, and no
   MCP servers, and its Bash runs in the Claude Code sandbox with the checkout
   and its Git directory write-denied. Bash can write scratch files only to
   `$TMPDIR` and has no network, so a command that writes into the tree (a
   build, a test run with in-tree output) fails there. Give such a command to
   a write seat instead. A codex seat runs in the Codex sandbox: `read-only`,
   or `workspace-write` with network for a write seat. The Codex sandbox keeps
   `.git` read-only, so a codex write seat leaves its changes uncommitted. Do
   not ask it to commit. Commit its diff yourself.
4. **Collect.** Wait for every background command to finish. `claude-worker`
   exits 0 on success, 1 when the worker run failed, 2 on a usage error, and 3
   when the backend is not configured: the worker profile, the provider API
   key, the `codex` executable or its login, or the sandbox commands (`bwrap`
   and `socat` on Linux), or when `CLAUDE_WORKER_ISOLATION=sbx` and `sbx` does
   not work. Read `report.md` and `report.md.meta.json` for each seat. The
   `isolation` field of the meta file is `codex-sandbox` (codex seat),
   `claude-code-sandbox` (read-only claude seat), `sbx` (claude write seat in
   a microVM), or `none` (claude write seat on the host).
5. **Score.** Run `claude-worker eval <report.md>...` on the panel's reports.
   It scores each exchange from files and Git state only: the run result,
   the brief paths, the report sections, the claimed changed files against
   the worktree, and (codex) the commands that the report cites against the
   commands that ran. A `fail` line is a fact about that seat. Name it in your
   summary and weigh the seat's report with it.
6. **Own the result.** Treat each report like a subagent result. Review the
   worktree diff yourself and write your own summary. Do not pass a report
   through.

## Failures

- Standard error `warning: isolation none`: `sbx` does not work on this host,
  so the write seat ran on the host without a microVM. The run is valid. Tell
  the user once per task, with the reason that the warning gives.

- Exit 1: count the seat as a dropout and apply the calling skill's dropout rule
  (for example arena continues with N-1). Say which seat dropped and why.
- Exit 3: stop routing to `claude-worker` for this task. Tell the user the reason
  that `claude-worker` printed, run the seat with `inherit-parent` instead, and
  say so in the reply.
- A follow-up, retry, or next round always starts a fresh worker with a
  consolidated brief (the original brief, every later directive, and the prior
  report). Workers keep no state between runs.

## Cost visibility

`claude-worker usage` summarizes the token usage that each worker reported, per
model, from the local ledger. Use it when the user asks how much worker provider
capacity a task used.

# AGENTS.md

This repository installs one agent stack on Linux, macOS, and Claude Code cloud
sessions: Claude Code, pstack, `claude-worker`, ai-memory, and RTK. Bash and
Python 3.11+ standard library only. There is no build step.

## Commands

| Need | Command |
| --- | --- |
| Check a change (required; no network, temporary HOME) | `./test.sh --repo-only` |
| Check Bash syntax only | `bash -n apply.sh test.sh lib/*.bash bin/claude-worker bin/claude-worker-key shell/claude.bash` |
| Check this machine's installation | `./test.sh` |
| Check the worker provider | `claude-worker doctor` |

CI runs the first two on Ubuntu and macOS (`.github/workflows/test.yml`).

Do not run `./apply.sh` to test a change. It changes the real home directory.
The fixtures in `test.sh` source it with a temporary HOME.

## Layout

| Path | Content |
| --- | --- |
| `core/policy.md` | Agent policy for each harness. No harness or plugin names. |
| `claude/adapter.md` | Policy that applies only to Claude Code, pstack, and ai-memory. |
| `claude/rules/` | Copied to `~/.claude/rules/`: the pstack role table and the worker rules. |
| `claude/worker/` | Worker contract, provider settings, and model roster. |
| `apply.sh`, `lib/` | Installer. `lib/README.md` lists which file owns what. |
| `bin/`, `lib/worker_run.py` | `claude-worker` and its key helper. |
| `test.sh` | All fixtures and checks. |
| `docs/proposals/` | Design decisions and the plan. |

`apply.sh` joins `core/policy.md`, `claude/adapter.md`, and the line `@RTK.md`
into `~/.claude/CLAUDE.md`. The root `CLAUDE.md` only imports this file.

## Traps

- Edit the source here, not the copy in `~/.claude/`. The next apply replaces the copy.
- Do not add `@RTK.md` to a source file. `apply.sh` stops if it finds one.
- Do not add a `CLAUDE.md` below the root. Claude Code loads nested ones.
- Scripts must run on macOS Bash 3.2 and BSD tools. No associative arrays, no `mapfile`, no GNU-only flags.
- Do not run `/pstack:setup-pstack`. It drops each `worker/` entry. Edit `claude/rules/pstack-models.md`.
- Each `worker/<alias>` in the role table needs a row in `claude/worker/models.tsv`.
- Worker provider names stay in `claude/worker/`. A check rejects old provider names in the scripts.
- This repository is public. Do not commit secrets, or facts about an employer.

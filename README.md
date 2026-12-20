# Agents

Claude Code agent stack with the [pstack](https://github.com/cursor/plugins/tree/main/pstack)
workflow. Opus on the Claude Pro plan is the main session. pstack roles that
name `worker/<alias>` run as separate worker processes on one of two backends:
Codex (`codex exec` on the ChatGPT plan, GPT-6.2 Astra and Sol) or headless
Claude Code on a second model provider (OpenCode Go). The role table puts
every worker seat on Codex.

The dotfiles installer clones this repository into
`~/.local/share/dotfiles/agents`. This repository owns the agent setup; it does
not depend on the dotfiles checkout.

## Context

The previous `main` installed an OpenCode V2 stack. This setup replaces it. It
keeps two components from that stack, ai-memory and RTK, and drops the rest
(OpenCode, Plannotator, Learn, the MCP servers, and the skill catalog). pstack
supplies the workflow skills.

Claude Code subagents can only run Claude models on the plan of the main
session. pstack gets its counter-arguments from model diversity (rival designs
in `/pstack:arena`, adversaries in `/pstack:interrogate`, a judge from another
model family). This setup adds that diversity without leaving Claude Code and
without routing the Pro login through a third-party tool:

```text
 You ──▶ claude (Opus, Claude Pro login, ~/.claude)
           │  pstack plugin: /pstack:poteto-mode, arena, interrogate, ...
           │  ~/.claude/rules/pstack-models.md    role ──▶ model
           │  ~/.claude/rules/pstack-workers.md   worker/<alias> ──▶ claude-worker
           │
           ├── Agent tool ──▶ Claude subagents (opus/sonnet/haiku, Pro plan)
           │
           └── Bash, in background ──▶ claude-worker run --model worker/<alias> ...
                                         │  claude/worker/models.tsv: alias ──▶ backend
                         ┌───────────────┴────────────────┐
                         ▼ codex                          ▼ claude
          codex exec --json --model gpt-6.*      claude -p  CLAUDE_CONFIG_DIR=~/.claude-worker
          Codex login (~/.codex, ChatGPT)        ANTHROPIC_BASE_URL = provider.env
          Codex sandbox (read-only or            apiKeyHelper = claude-worker-key
          workspace-write)                       write seat: in its own Docker Sandboxes
                                                 microVM when sbx works (claude/sandboxes.md)
                         └───────────────┬────────────────┘
                     --dir: a worktree that Opus creates (write seat)
                     or the checkout it reads (read-only seat);
                     report.md back to Opus; claude-worker eval scores it
```

A **coordinator** is the main session that runs the pstack playbook. A
**worker** is one headless process (`codex exec` or `claude -p`) that does one
seat of a panel and returns a report file. A **worker backend** is the agent
harness of a worker. A **worker provider** is the Anthropic-compatible model
gateway that claude-backend workers call.

Codex workers need no plugin. The pstack seat contract is a file in and a file
out (`brief.md`, `report.md`), so `claude-worker` drives the Codex CLI the same
way it drives Claude Code. The official `openai/codex-plugin-cc` plugin wraps
the Codex app server for human-driven slash commands; it does not fill pstack
seats.

## Change the worker provider

Two files hold everything provider-specific:

- `claude/worker/provider.env`: base URL, model list URL, background model,
  smoke-test alias, and the file and variable that hold the API key.
- `claude/worker/models.tsv`: the roster of aliases, provider model ids, model
  families, and allowances.

Edit both, update the `worker/<alias>` values in
`claude/rules/pstack-models.md` when aliases change, then run `./apply.sh` and
`claude-worker doctor`.

## Quick Start

Prerequisites: Bash, curl, Git, and Python 3.11+. Linux also needs a systemd
user manager and `bwrap` and `socat` (the Claude Code sandbox for read-only
worker seats; Arch: `sudo pacman -S bubblewrap socat`; Ubuntu:
`sudo apt install bubblewrap socat`). With `yay` (Arch), apply installs
`ai-memory` from the AUR; without it (Ubuntu, WSL2), apply installs the
pinned upstream release bundle, verified by SHA256, as on macOS. WSL2 needs
systemd (`[boot] systemd=true` in `/etc/wsl.conf`). macOS needs Homebrew.
Codex seats need the Codex CLI (`npm install -g @openai/codex`) and one
`codex login` with the ChatGPT plan.

```sh
./apply.sh
source ~/.bash_aliases
claude            # once: log in with the Claude Pro plan, then /exit
./test.sh
codex login        # once, for the codex worker seats
claude-worker doctor --live
claude-worker e2e --model worker/sol-low
```

For the OpenCode Go provider, put the key in `~/.config/ai-memory/env` as
`OPENCODE_API_KEY=...` before you use `worker/` roles. You own that file;
`apply.sh` never rewrites it. ai-memory uses the same key for its LLM jobs when
the file also sets `AI_MEMORY_LLM_PROVIDER=opencode` and `AI_MEMORY_LLM_MODEL`
(see [ai-memory/README.md](ai-memory/README.md#llm)).

The full validation checklist and daily usage are in
[`claude/README.md`](claude/README.md).

### Optional: write seats in microVMs

On a Mac with Apple silicon or on Ubuntu 24.04+ with KVM, install Docker
Sandboxes (`sbx`) and sign in. `claude-worker` then runs each write seat in
its own microVM. Other hosts (Arch, a WSL2 without nested virtualization,
Claude Code cloud sessions) run write seats on the host with a warning. See
[`claude/sandboxes.md`](claude/sandboxes.md).

### Claude Code cloud sessions

`./apply.sh --cloud` installs the stack without ai-memory and the Bash
wrapper, for a claude.ai cloud environment. Paste
[`cloud/setup.sh`](cloud/setup.sh) into the environment's setup script and
store the OpenCode Go key as a network secret. The steps are in
[`cloud/README.md`](cloud/README.md).

## Components

| Component | Version | Documentation |
| --- | --- | --- |
| Claude Code, pstack, workers | Claude Code 2.1.287 or newer; pstack from the `cursor-plugins` marketplace | [claude/README.md](claude/README.md) |
| ai-memory service | 3.3.1 | [ai-memory/README.md](ai-memory/README.md) |
| RTK | v1.1.0 | `lib/rtk.bash` |
| Bash entry point | | [shell/README.md](shell/README.md) |
| Shared helpers | | [lib/README.md](lib/README.md) |
| Global agent policy | | [CLAUDE.md](CLAUDE.md) |

## What apply.sh changes

| Path | Owner | Content |
| --- | --- | --- |
| `~/.local/bin/claude` | Claude Code installer | Native Claude Code. |
| `~/.claude/CLAUDE.md` | apply.sh | The repository `CLAUDE.md` plus a last `@RTK.md` line. The source has no import, because Claude Code resolves `@RTK.md` relative to the file and the repository has no `RTK.md`. |
| `~/.claude/rules/{pstack-models,pstack-workers}.md` | apply.sh | Managed copies of `claude/rules/`. |
| `~/.claude/rules/ai-memory.md` | ai-memory | Generated routing instructions. |
| `~/.claude/settings.json` | shared | apply.sh sets `model`, adds `claude-worker` allow rules, and enables the built-in `cc-plugin-you-should-know@builtin` mod; ai-memory and RTK add hooks; the plugin manager adds the pstack entry to `enabledPlugins`. |
| `~/.claude/skills/` | ai-memory | Five ai-memory skills. |
| `~/.claude-worker/` | apply.sh | Worker profile: `CLAUDE.md` (from `claude/worker/contract.md`, plus the `@RTK.md` line), `settings.json` (provider base URL, `apiKeyHelper`), RTK hook. |
| `~/.local/bin/claude-worker`, `~/.local/bin/claude-worker-key` | apply.sh | Symlinks to `bin/`. |
| `~/.bash_aliases`, `~/.bash_profile` | apply.sh | Marked blocks only. The retired OpenCode block is removed. |

When a managed copy (`CLAUDE.md`, a pstack rule, or the worker `CLAUDE.md`)
differs from the repository file, apply.sh first copies it to
`<file>.bak-<UTC timestamp>` next to it, then replaces it. A backup does not end in
`.md`, so Claude Code does not load it as a rule.

apply.sh does not delete the old OpenCode installation (`~/.opencode`,
`~/.config/opencode`, the OpenCode server service), the old shared skills in
`~/.agents/skills`, or an old `~/.claude-go` profile from an earlier build of
this branch. Remove those by hand when you no longer need them.

`./test.sh --repo-only` runs the deterministic fixtures with a temporary HOME
and fake executables. It never changes the workstation and never uses the
network.

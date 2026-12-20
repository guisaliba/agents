# Claude Code cloud sessions

Run the pstack workflow in Claude Code cloud sessions (claude.ai/code, the
Claude app's Code tab, `claude --cloud`) with no machine of your own.

## How it connects

A cloud session has two independent parts:

- **Repository**: the project you work on. The session clones it.
- **Environment**: the VM configuration. Its setup script installs this agent
  stack into the VM, for every repository you pick with that environment.

So the stack lives in the environment, not in each repository. Pick the
environment below with any repository, and the session has pstack, the role
table, and the OpenCode Go workers.

## What the cloud profile installs

`cloud/setup.sh` clones this repository to `/opt/agents` and runs
`apply.sh --cloud`, which installs:

- `~/.claude/CLAUDE.md` and the pstack rules (`pstack-models.md`,
  `pstack-workers.md`), with Opus as the main model;
- the pstack plugin;
- the worker profile (`~/.claude-worker`) and `claude-worker`, linked into
  `/usr/local/bin`;
- RTK, wired to both profiles;
- `bubblewrap` and `socat`, for the read-only worker sandbox and the Codex
  sandbox;
- the Codex CLI (`npm install -g @openai/codex@0.177.4`), for codex-backend
  worker seats.

Not in the cloud profile: microVM isolation of write seats (a cloud VM has no
KVM, so `claude-worker` runs write seats on the VM and prints
`warning: isolation none`; see [`../claude/sandboxes.md`](../claude/sandboxes.md)),
ai-memory (a cloud VM has no systemd, and nothing in
it stays after the session) and the Bash `claude` wrapper.

## Set up the environment (once)

At claude.ai/code, open the environment selector under the message box. Add an
environment, or open the settings of an existing one.

1. **Network access**: **Trusted** is enough. Its default list includes
   `claude.ai` and the GitHub hosts that the RTK installer uses, and a
   network-secret host (`opencode.ai`, step 2) can be reached at every access
   level. **Full** also works. With the environment-variable fallback below,
   use **Full**, or **Custom** with `opencode.ai` plus the default list.

2. **Network secrets** > **Add secret**, type **Bearer**:
   - **Name**: `OpenCode Go`
   - **Allowed websites**: `opencode.ai`
   - **Custom headers**, two rows, both with your OpenCode Go key as the value:
     - `Authorization`, prefix `Bearer`
     - `x-api-key`, no prefix

   Claude Code sends the worker key in both headers (measured with
   `apiKeyHelper`), so the secret must set both. Inside the VM, the worker
   sends the placeholder `network-secret-placeholder`, and the agent proxy
   puts the real key on the request after it leaves the VM.

3. **Setup script**: paste the content of [`setup.sh`](setup.sh).

4. Save.

### Fallback: the key as an environment variable

If the network secret does not reach the provider (`claude-worker doctor
--live` fails on the live model list or the live run), put the key in the
environment's **Environment variables** instead:

```text
OPENCODE_API_KEY=<your OpenCode Go key>
```

`claude-worker-key` uses it before the network-secret placeholder. Anyone who
can use the environment can read its variables, and every command in the
session can read the key.

## Codex worker seats in a cloud session

A codex seat uses the Codex login of the VM, and a VM starts with none. The
login is per session: the VM and its `~/.codex/auth.json` go away with the
session. Workers keep running without it: a codex seat exits 3, and pstack
runs that seat on the parent model and says so.

To log in, ask Claude in the session to run `codex login --device-auth` in
the background and show you its link and one-time code. Open the link on any
device, sign in to ChatGPT, and enter the code. Device code login must be on
in the ChatGPT security settings of your account. Then `claude-worker doctor`
shows `ok    codex is logged in`.

Network: the login and the model calls use `auth.openai.com`, `chatgpt.com`,
and `api.openai.com`. All three answer from a session with **Full** network
access (measured on 2026-12-08). With **Trusted** or **Custom**, add the three
hosts. Whether **Trusted** already allows them is not verified.

Do not store `auth.json` as an environment variable or a network secret.
Codex refreshes its tokens during use and rewrites the file, so a stored
copy goes stale, and every command in the session could read it.

## Check a session

Start a session with the environment and any repository, then ask Claude to
run:

```bash
claude-worker doctor --live
```

Expected: every check is `ok`, and both live runs reply `READY` (the codex
checks need the login above). For a controlled run of one seat, run
`claude-worker e2e --model worker/sol-low`. Then try
`/pstack:poteto-mode` or `/pstack:arena` on a small task.

## Update to a newer `main`

The setup script runs once per environment snapshot, and a snapshot is kept
for about seven days. To pick up a new `main` at once, edit the setup script
(any change, such as a comment with the date) and save.

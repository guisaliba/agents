# Claude Code adapter

pstack is the main workflow: `/pstack:poteto-mode` and the skills it routes to. When an instruction in this file conflicts with a pstack skill, playbook, or principle, the pstack rule wins. The language rule is the only exception.

- Keep every section that a pstack playbook reply requires, also when the report becomes longer than the policy asks.
- "The smallest change that solves the full problem" is the pstack Laziness Protocol.
- A fact is what poteto-mode calls measured. A hypothesis is what poteto-mode calls inferred or a guess.
- Test-driven development is `/pstack:tdd`.

This workstation loads generated ai-memory routing from `~/.claude/rules/ai-memory.md`. Do not install or refresh an ai-memory routing block in a project `CLAUDE.md` or `AGENTS.md` unless the user or that project explicitly requires it.

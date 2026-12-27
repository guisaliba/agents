# pstack model configuration. One line per role. Delete a line to fall back to the skill default.
# Managed by guisaliba/agents apply.sh. Edit claude/rules/pstack-models.md there. Do not run /pstack:setup-pstack.
# `<model> <effort>` runs a Claude subagent on the Claude Pro plan. `worker/<alias>` runs claude-worker (rules/pstack-workers.md).
# defaults: 3
# budget: large (xhigh)
# Worker seats run on Codex (ChatGPT plan): astra = gpt-6.2-astra, sol = gpt-6.2-sol, the suffix is the reasoning effort.
# Sol takes the complex, many-run, and read-only seats; Astra 6.2 the frequent write seats. While codex is off, each codex seat runs its roster fallback (claude-worker models).
# minimax-m4 (OpenCode Go) keeps one interrogate seat: a non-GPT model family, and a reviewer that runs without a Codex login.
feature, refactoring: worker/astra-high
bug-fix: worker/astra-high
perf-issue: worker/sol-xhigh
hillclimb: worker/sol-medium
judgment and prose: opus xhigh
hardest tasks: opus xhigh
how explorer: worker/sol-medium
how explainer: opus high
why investigators: worker/sol-high
why synthesizer: opus high
reflect tooling: worker/sol-high
reflect judgment, divergent, synthesizer: opus high
arena runners: inherit-parent, worker/sol-xhigh, worker/sol-high
arena cross-judge pool: worker/sol-high, worker/minimax-m4
swarm workers: worker/sol-low
architect runners: inherit-parent, worker/sol-xhigh, worker/sol-high
interrogate reviewers: worker/sol-xhigh, worker/sol-high, worker/astra-high, worker/minimax-m4

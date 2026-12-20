# pstack model configuration. One line per role. Delete a line to fall back to the skill default.
# Managed by guisaliba/agents apply.sh. Edit claude/rules/pstack-models.md there. Do not run /pstack:setup-pstack.
# `<model> <effort>` runs a Claude subagent on the Claude Pro plan. `worker/<alias>` runs claude-worker (rules/pstack-workers.md).
# budget: large (xhigh)
# Worker seats run on Codex (ChatGPT plan): astra = gpt-6.2-astra, astra-6.3 = gpt-6.3-astra, sol = gpt-6.2-sol, the suffix is the reasoning effort.
# Astra 6.3 takes the complex seats (perf, design bakeoffs, judge, lead adversary); Astra 6.2 the frequent write seats; Sol the fast, many-run, and read-only seats.
# minimax-m4 (OpenCode Go) keeps one interrogate seat: a non-GPT model family, and a reviewer that runs without a Codex login.
feature, refactoring: worker/astra-high
bug-fix: worker/astra-high
perf-issue: worker/astra-6.3-xhigh
hillclimb: worker/sol-medium
judgment and prose: opus xhigh
hardest tasks: opus xhigh
how explorer: worker/sol-medium
how explainer: opus high
why investigators: worker/sol-high
why synthesizer: opus high
reflect tooling: worker/sol-high
reflect judgment, divergent, synthesizer: opus high
arena runners: inherit-parent, worker/astra-6.3-xhigh, worker/sol-xhigh
arena cross-judge pool: worker/astra-6.3-high, worker/sol-high
swarm workers: worker/sol-low
architect runners: inherit-parent, worker/astra-6.3-xhigh, worker/sol-xhigh
interrogate reviewers: worker/astra-6.3-xhigh, worker/sol-xhigh, worker/astra-high, worker/minimax-m4

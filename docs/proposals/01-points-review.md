# Review of the design points

Status: proposal. Nothing in this directory is installed by `apply.sh`.

Each point has one verdict: **keep**, **change**, or **discard**. The evidence
is a source or a measurement in this repository. "Hypothesis" marks a claim
without direct evidence.

## Verdicts

| # | Point | Verdict | Reason |
| --- | --- | --- | --- |
| 1 | Attention gets diluted across noise | Keep | Performance drops as input grows, and one distractor is enough to lower it [1]. Models use the start and the end of the context better than the middle [2]. |
| 2a | Treat the context window as L1 cache | Change | The goal is correct (small, relevant, close). The mechanism is different. See [the cache model](02-core-design.md#context-model). |
| 2b | Temporal and spatial locality apply | Keep | Temporal: information used now is used again in the same task. Spatial: a definition is used with its contract, its callers, and its test. |
| 2c | The provider cache matters for cost | Keep | A cache read costs 0.025 to 0.1 of the base input price. The match is an exact prefix, so one early change recomputes everything after it [3]. |
| 2d | A provider cache miss causes hallucinations or wrong intent | **Discard** | "Prompt caching has no effect on output token generation. The response you receive is identical" [3]. A miss costs money and time only. Noise in the context causes the quality loss. |
| 3a | Never send an entire repository | Keep | Follows from 1. |
| 3b | Always use cheap read-only scouts | Change | The evidence is mixed. A scout cut main-agent tokens by up to 60% and raised the resolution rate by up to 5.5 points [4]. But subagents in Codex cost 3.0 times more with no detectable gain [5], and 41.8% of the failures of a search-subagent design occurred at the hand-off, mostly without a warning [6]. Use a scout only when the search output is large and the answer is small. |
| 3c | A clean `AGENTS.md` makes each run start warm | Change | Human-written files: +2.4% success, not statistically significant (p = 21%), and up to 19% more cost. Files that a model wrote: no gain, and 20% to 23% more cost [7]. Keep it short, written by a person, and limited to facts that the agent cannot find quickly. |
| 4a | Strict contracts at each edge | Keep | A contract is what lets an agent read one side of a boundary only. Type checks also make the contract a deterministic check. |
| 4b | Modules of about 500 lines | **Discard as a rule** | A controlled experiment split all files to 500 lines or less: 480 runs, two models, same tasks. Input tokens were 1.03 times the original (95% interval 0.97 to 1.08) [8]. The limit that can matter is one file read (about 2,000 lines). Split by responsibility, not by line count. |
| 5 | Deterministic verification harness per repository | Keep, with one correction | This is not an eval. A **verification harness** checks the code: same input, same verdict. An **eval** measures the agent: many trials, one pass rate. The eval uses the harness as its **grader**. The cited guide [9] is about evals. |
| 6 | A factory that builds this per codebase | Keep | pstack already has the factory for the harness: `/pstack:create-verification-skill`. The factory for the eval set is missing. |
| 7a | Use `/eval-builder` on Claude Code | Keep | Official documentation exists [10]. It measures `/code-review`, not the agent that writes the code. |
| 7b | `/eval-builder` can evaluate your own code instead of `/code-review` | **Discard** | The documentation names two targets only: `/code-review`, and custom classifiers for Claude Approvals [10]. Point 9 covers what you want here. |
| 7c | It builds evals for any custom classifier | Change | Only Claude Approvals classifiers with `criteria` or `ordinal` outputs [10]. |
| 7d | Commit the test set | Keep | See [why](#why-commit-the-test-set). |
| 8 | Agents write `REVIEW.md` rules from the gaps | Keep, with a gate | Test each rule before the merge. The tool needs 20 pull requests with a bug before it holds back a third of them as a final check [10]. Without that **holdout set**, a rule can fit the known bugs only (**overfitting**). |
| 9 | Private benchmark of 15 real bugs and refactors | Keep, with a limit | 15 tasks find large differences only. See [what 15 tasks can prove](#what-15-tasks-can-prove). |
| 10 | Agent-agnostic design | Keep | Open formats exist now: `AGENTS.md` [11], Agent Skills [12], Agent Plugins [13]. For one model, the harness has little effect on the success rate and a large effect on cost [5]. So the core must not depend on the harness. |
| 11 | Put everything in one `AGENTS.md` | Discard | You said this also. An always-loaded file is the most expensive place for a rule. |
| 12 | Map all MCP servers and use live context | Change | Map all, load few, read-only first. See [live context](02-core-design.md#live-context). |

## Why commit the test set

- **Comparable scores.** Two scores compare only when the test set is the same.
- **Reviewed labels.** A wrong label ("this pull request introduced bug X") makes each later score wrong. A pull request lets a second person check it.
- **No rebuild cost.** The next person does not pay to mine the history again.
- **Do not commit it** to a public repository when a case describes a security bug that is not fixed everywhere.

## What 15 tasks can prove

Calculated for this review (Wilson interval, exact McNemar test):

| Result | 95% interval of the true pass rate |
| --- | --- |
| 12 of 15 pass (80%) | 55% to 93% |
| 48 of 60 pass (80%) | 68% to 88% |

- For two models on the same 15 tasks, compare task by task (**paired comparison**).
- Count only the tasks where the two models disagree. The difference is significant (p < 0.05) at 6 to 0, 8 to 1, or 10 to 2. It is not significant at 7 to 1 (p = 0.07) or 9 to 2 (p = 0.07).
- More trials per task make each task verdict more stable. They do not replace more tasks.
- Start with 15 and grow. Anthropic recommends 20 to 50 tasks from real failures [14].

## Is it feasible here

Measured on 2026-12-27 in this repository:

- 21 fix commits changed code and `test.sh` together.
- For each one, the new `test.sh` ran on the parent commit and on the fix commit.
- 18 failed before and passed after (**fail-to-pass**). One of them is the full stack rewrite, so 17 are usable candidates.
- 3 were rejected. One is a race condition whose test also passes on the broken code. Two fail in this container after the fix also.
- A person must still check each prompt. Some tests need one exact string, and the prompt must state it.

## Sources

1. [Context rot, Chroma](https://www.trychroma.com/research/context-rot)
2. [Lost in the middle, TACL 2024](https://aclanthology.org/2024.tacl-1.9.pdf)
3. [Prompt caching, Claude API](https://platform.claude.com/docs/en/build-with-claude/prompt-caching.md)
4. [FastContext, arXiv 2606.14066](https://arxiv.org/html/2606.14066v3). The token figure excludes the tokens of the scout.
5. [HarnessTax, arXiv 2612.05657](https://arxiv.org/abs/2612.05657)
6. [Deep agentic search, arXiv 2608.01507](https://arxiv.org/abs/2608.01507)
7. [Evaluating AGENTS.md, arXiv 2602.11988](https://arxiv.org/abs/2602.11988)
8. [Sokrates size experiment](https://zeljkoobrenovic.github.io/sokrates-size-experiment/). One Java codebase, local edits, one harness.
9. [Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests.md)
10. [/eval-builder](https://code.claude.com/docs/en/eval-builder)
11. [AGENTS.md](https://agents.md/)
12. [Agent Skills specification](https://agentskills.io/specification)
13. [Agent Plugins](https://agent-plugins.org/)
14. [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

## Review of this proposal

One reviewer from another model family (`worker/minimax-m4`, read-only) checked
these documents against the repository on 2026-12-27.

- It reported 8 findings. The documents now include the corrections for 6 of them and for the correct parts of the other 2.
- Rejected: "the `# defaults: 3` fact is not proven". The reviewer could not read the plugin. The installed pstack 0.15.51 contains the rule.
- Partly rejected: "remove the context lines from the policy". Two of the six stay, because the core must work without pstack.
- The Codex reviewers of the interrogate panel did not run. This container has no Codex login.

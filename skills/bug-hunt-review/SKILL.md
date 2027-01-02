---
name: bug-hunt-review
description: Review a code change for bugs and return graded findings as JSON. Leading hunters look for bugs, a neutral verifier checks each report, and only bugs a user hits in ordinary use come back as important. Use for the review step of task-lifecycle-claude, or when asked for a bug review of a diff, branch or PR.
---

# Bug-hunt review

A code review built on the sycophancy lesson (Agentic Coding School, "Using Sycophancy to Find More Bugs"): **hunters** are told the change has bugs and sent to find them, because a leading prompt surfaces more real bugs; a **verifier** then checks every report neutrally ("I just received some bug reports... I'm not sure whether each one is real"), so only checked bugs reach the fixer.

## Run it

From the repo root, on the branch with the change:

```bash
<skill>/scripts/review.sh <brief-file> <diff command>
# e.g. review.sh "$tmp/brief.md" git diff origin/main...HEAD
```

`<skill>` is this folder. The script starts every agent itself, as headless sessions of DeepSeek V4.1 Flash 1214 (`opencode-go/deepseek-v4.1-flash`) at `xhigh` effort (`high` from OpenCode). A **reader** loads the brief, the changed files and the unchanged files they lean on (`kit/pack.py`). Each hunter and the verifier is a fork of the reader, so it reads all of that from the prompt cache. Three hunters run at the same time, one for each file in `kit/hunters/`, and one verifier checks all their reports. `BUG_HUNT_MODEL` overrides the model and `BUG_HUNT_EFFORT` the effort for every agent; `BUG_HUNT_<HUNTER>_MODEL` and `BUG_HUNT_<HUNTER>_EFFORT` (`STATE`, `FAILURES` or `JOURNEYS`) override one hunter. The script prints a JSON array on stdout and a one-line run summary on stderr, which stays out of the PR.

Only exit code 0 is a review, and there `[]` means no findings. On any other exit code the review is unavailable: stdout is empty and stderr gives the reason, such as a rejected diff command, or a hunter or verifier with no complete answer after two tries.

**The brief** is a markdown file the hunters read as the author's account of the change: the issue or spec, and, under their own headings, anything else the reviewers need, such as the repo's review rules or a round-1 ledger. Leave out the builder's notes.

## The findings

Each item has `file`, `line`, `summary` (ending in `Fix:`), `failure_scenario`, `severity` and `verdict`.

| severity | meaning |
|---|---|
| `important` | The verifier traced it, it is new in this change, and a regular user would meet it at least about once a month, doing something on purpose, and see a wrong result. Or it can lose or corrupt saved data, however rarely. |
| `pre_existing` | As `important`, but the version before the change does the same wrong thing. |
| `nit` | Real, new or old, but rarer than that, or not seen by the user, or not settled. |

| verdict | meaning |
|---|---|
| `confirmed` | The verifier followed the scenario to the wrong result. |
| `spec_conflict` | Followed to the result, and the brief calls that result intended or accepted. |
| `unsettled` | Nobody could trace it either way. Never `important`. |

A report is dropped when the verifier names the line of code that stops it, or when the result breaks nothing: a choice that works as the repo's documents say, or a wish for something nobody promised.

## Change it

The wording of `kit/hunter.md` and `kit/verifier.md` decides what is found and what is kept. `BUG_HUNT_LOG=<folder>` keeps what each agent was asked and answered. Measure a change on several PRs with known bugs before you keep it: one run on one PR says little.

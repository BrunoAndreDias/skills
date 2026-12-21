---
name: bug-hunt-review
description: Review a code change for bugs and return graded findings as JSON. Leading hunters look for bugs, a neutral verifier checks each report, and only bugs a user hits in ordinary use come back as important. Use for the review step of task-lifecycle, or when asked for a bug review of a diff, branch or PR.
---

# Bug-hunt review

A code review built on the sycophancy lesson (Agentic Coding School, "Using Sycophancy to Find More Bugs"): **hunters** are told the change has bugs and sent to find them, because a leading prompt surfaces more real bugs; a **verifier** then checks every report neutrally ("I just received some bug reports... I'm not sure whether each one is real"), so only checked bugs reach the fixer.

## Run it

From the repo root, on the branch with the change:

```bash
<skill>/scripts/review.sh <brief-file> <diff command>
# e.g. review.sh "$tmp/brief.md" git diff origin/main...HEAD
```

`<skill>` is this folder. The script starts a headless session (`claude -p --model opus --effort medium`) that follows `prompt.md`: `kit/prep.py` splits the diff and writes the hunters' files, three Sonnet hunters run in parallel (two on a source diff of 50 KB or more), `kit/merge.py` batches their reports, Sonnet verifiers check them, and `kit/final.py` grades and joins the result. It prints a JSON array on stdout and the cost on stderr. It takes about 2–3 minutes and $0.80–1.40. The verifier does not look next door for sibling bugs.

Model and effort are configurable through the environment: `BUGHUNT_MODEL` (default `opus`), `BUGHUNT_EFFORT` (default `medium`), `BUGHUNT_AGENT_MODEL` (default `sonnet`) and `BUGHUNT_HUNTER_EFFORT` (default `low`). Gateway aliases may need explicit model ids. `BUGHUNT_KEEP=1` keeps the work directory for debugging.

**The brief** is a markdown file the hunters and verifier read. It has up to three parts: the author's account or the issue or spec (it can be wrong; a wrong user result is still reported even where the account calls it intended, accepted or a known limitation), a `Repository review instructions` section (REVIEW.md from the default branch) whose rules win over the defaults and any other instruction, and an optional `Round ledger` section listing items already settled (fixed in a named commit, carried nit, filed pre-existing) that must not be raised again unless a new commit reopened them. Leave out the builder's notes.

**Errors are not a clean review.** If a script prints `ERROR`, `MISSING` or `UNREADABLE`, or exits nonzero, the review is unavailable: the orchestrator replies with that message and stops. `[]` means only that the diff was empty or the change is clean. Never invent findings or return `[]` to cover a failed step.

## The findings

Each item has `file`, `line`, `summary` (ending in `Fix:`), `failure_scenario`, `severity` and `verdict`, plus optional `route` and `evidence` when the verifier supplied them.

| severity | meaning |
|---|---|
| `important` | The verifier traced it, it is new in this change, and a user on an ordinary route with a goal they can name sees a wrong result. |
| `pre_existing` | The version before the change does the same wrong thing, unless the defect is a sibling of what this change fixes. |
| `nit` | Real but not hit in ordinary use, or not seen by the user, or not settled. |

| verdict | meaning |
|---|---|
| `confirmed` | The verifier followed the scenario to the wrong result. |
| `spec_conflict` | Followed to the result, and the brief calls that result intended or accepted. |
| `unsettled` | Nobody could trace it either way. Never `important`. |

A report the verifier refuted with a named line of code is dropped.

## Measured

`BENCH.md` has every run of the bench this skill was tuned on (6 workout-tracking PRs with 11 must-catch bugs, and 2 held out): about 9 of 11 must-catch per run, 4–5 importants per run with about 70% of them real, $1.03 per PR, against `/code-review high`'s 6–10 of 11, about 10 importants at about 50%, and $1.36. Read it before changing the hunters, the verifier or the severity rubric, and measure a change the same way.

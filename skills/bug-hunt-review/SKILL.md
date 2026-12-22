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

`<skill>` is this folder. The script starts a headless Opus session (`claude -p --model opus --effort medium`) that follows `prompt.md`: `kit/prep.py` splits the diff and writes the hunters' files, three Sonnet hunters run in parallel (two on a source diff of 50 KB or more), `kit/merge.py` batches their reports, Sonnet verifiers check them, and `kit/final.py` grades and joins the result. Hunters and verifiers run at low effort. It prints a JSON array on stdout and a one-line run summary on stderr, which stays out of the PR.

**The brief** is a markdown file the hunters read as the author's account of the change: the issue or spec, and, under their own headings, anything else the reviewers need, such as the repo's review rules or a round-1 ledger. Leave out the builder's notes.

## The findings

Each item has `file`, `line`, `summary` (ending in `Fix:`), `failure_scenario`, `severity` and `verdict`.

| severity | meaning |
|---|---|
| `important` | The verifier traced it, it is new in this change, and a user on an ordinary route with a goal they can name sees a wrong result. |
| `pre_existing` | The version before the change does the same wrong thing. |
| `nit` | Real but not hit in ordinary use, or not seen by the user, or not settled. |

| verdict | meaning |
|---|---|
| `confirmed` | The verifier followed the scenario to the wrong result. |
| `spec_conflict` | Followed to the result, and the brief calls that result intended or accepted. |
| `unsettled` | Nobody could trace it either way. Never `important`. |

A report the verifier refuted with a named line of code is dropped.

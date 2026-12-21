# Bench results

> Note: the numbers below are rev 9. The current hardening and extension changes have not been re-benchmarked yet.

How this skill was measured, for the next round of tuning. Each review ran headless as `claude -p --model opus --effort medium` on a copy of a workout-tracking PR, with the PR body as the brief. "A built-in" is Claude Code's `/code-review high`; rev 2 to rev 9 are earlier versions of this skill, rev 9 being the one in this folder. The answer key (56 issues, labelled by neutral Sonnet checks) lived in the bench and was not kept.

Every row is one run. Dev set = 6 PRs with 11 must-catch issues. Held out = #509 (later bug #510) and #582 (later bug #583, visual).

| run | PRs | must-catch | findings | false | importants | important-precision | $/PR | max $ | mean wall |
|---|---|---|---|---|---|---|---|---|---|
| A built-in, run 1 | 6 | 10/11 | 10 | 0 | 10 | 60% (3/5, 5 unsure) | 1.34 | 1.90 | 209 s |
| A2 built-in, run 2 | 6 | 6/11 | 9 | 1 | 9 | 40% (2/5, 4 unsure) | 1.37 | 2.52 | 215 s |
| F rev 2 | 6 | 11/11 | 49 | 18 | 27 | 20% (4/20, 7 unsure) | 2.03 | 3.41 | 355 s |
| I rev 6, run 1 | 6 | 11/11 | 27 | 4 | 3 | 67% (2/3) | 1.06 | 1.35 | 180 s |
| I2 rev 6, run 2 | 6 | 9/11 | 27 | 4 | 4 | 100% (3/3, 1 unsure) | 1.01 | 1.31 | 314 s (one run hung) |
| J rev 7, run 1 | 6 | 10/11 | 29 | 3 | 5 | 75% (3/4, 1 unsure) | 1.16 | 2.15 | 162 s |
| J2 rev 7, run 2 | 6 | 10/11 | 27 | 6 | 5 | 67% (2/3, 2 unsure) | 1.11 | 1.67 | 148 s |
| K rev 8 (4 PRs, cut by the usage limit) | 4 | 8/9 | 16 | 1 | 3 | 100% (3/3) | 0.88 | 0.92 | 111 s |
| **L rev 9, run 1** | 6 | 9/11 | 25 | 6 | 5 | 75% (3/4, 1 unsure) | 1.03 | 1.37 | 152 s |
| **L2 rev 9, run 2** | 6 | 9/11 | 25 | 5 | 4 | 67% (2/3, 1 unsure) | 1.03 | 1.28 | 156 s |
| A built-in, held out | 2 | 0/2 | 3 | 2 | 3 | 0% (0/3) | 1.60 | 1.62 | 251 s |
| I rev 6, held out | 2 | 0/2 | 10 | 7 | 2 | 50% (1/2) | 1.13 | 1.23 | 204 s |
| **L rev 9, held out** | 2 | 1/2 | 12 | 3 | 2 | 50% (1/2) | 1.11 | 1.27 | 178 s |

"False" counts findings the key marks not real. Important-precision counts importants the key marks real and user-hit, over importants with a settled label.

## Against the targets

- Stable recall: not reached by any revision. Per run, rev 6 got 11 and 9 of 11, rev 7 got 10 and 10, rev 9 got 9 and 9. The built-in got 10 and 6.
- Important-precision 90%: not reached. Rev 9 is 75% and 67% on dev and 50% held out, on 2 to 5 importants per run.
- Cost: rev 9 is $1.03 per PR, 3 cents over the $1.00 target, and under the $1.40 cap on all 14 runs. It costs 24% less than the built-in and half of rev 2.
- Wall time: about 2.5 minutes, under the built-in's 3.5.

## What is in rev 9

- Three hunters at low reasoning effort: state lifecycle; skipped steps and lost guarantees; values at the edges. A source diff of 50 KB or more gets two, with the last two leads merged.
- Each hunter file lists the changed files and functions and gives a turn budget set by diff size.
- Hunters write the shortest ordinary route to the bug. The verifier grades the plainest route and names the user's goal on it; no goal, no `important`.
- The verifier looks once at each confirmed bug's neighbours for the same defect. It added nothing in 18 runs and can go.
- Subagents run in the foreground and the prompt forbids timers and wakeups. That was the cause of the 15-minute hang; no run has hung since.

## Open labels

About 10 must-catch and important labels were never checked by the owner (for example whether 42-keystroke-weeks and 592-dictation-lost are hit in ordinary use), so the precision figures rest on the agents' labels.

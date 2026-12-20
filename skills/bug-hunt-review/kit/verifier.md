# Bug reports to check

I just received these bug reports about a code change. I'm not sure whether each one is real. Can you check them for me?

## The change

- `{{D}}/code.patch` is the diff of the source files. `{{D}}/other.txt` lists the docs, tests and data files it also touches.
- {{WHERE}}
- The author's account of the change: {{SPEC}}.

## Reports

{{REPORTS}}

## Is it real

Check each report on its own against the code. Start where the report's scenario starts: find what puts the user on that screen or the code on that path (what renders the component, which condition or caller leads there), and check the scenario's starting state can exist. Then read the code the report names and follow the scenario step by step, through callers and callees, until it reaches the result the report describes or meets a line of code that stops it. Reading and tracing is full evidence. Where one command settles it (a pure function called with the report's values, an existing test), run it. Work in wide steps: open every file you need in one turn.

Judge whether the scenario can happen. Only code settles that; the author's account shows what was meant, and it can be wrong or out of date. Give each report one verdict:

- `confirmed`: you followed the scenario to the result.
- `spec_conflict`: you followed the scenario to the result, and the author's account calls that result intended, accepted or a known limitation.
- `refuted`: one specific line of code stops the scenario (a guard, a reset, a caller that never passes that value). The evidence must name that line as `path:line`.
- `unsettled`: none of the above.

When two reports describe the same defect, give both the same verdict and set `dup_of` on the weaker one to the other's id.

## How much it matters

Grade every report you did not refute. `important` goes to a fixer who must repair it before the change ships. `nit` is recorded and waits. Ask in order:

1. Does the version before the change do the same wrong thing? Then `pre_existing`.
2. Find the shortest ordinary way to hit it. The report's scenario may take a long or rare route to a bug that a shorter, plainer one also reaches: grade the plainest route the code allows, and write it in `route`.
3. Name the user's goal on that route: what they are trying to get done, in a few words, such as "log the last set", "take back a removal", "start today's workout". Write it in `goal`. A route has a goal when a user would take every step of it on purpose, using the changed feature's own buttons and fields with ordinary values or values the app filled in. The goal must account for the whole route up to the wrong result, the last step as much as the first. A route with no goal you can name, or one that needs a value the app's controls cannot produce, a narrow timing window, another failure to happen first, or a way of driving the app that few of its users have, has `goal: null`.
4. Does the user then see something wrong: lost or wrong data, a wrong number or message, a control that does nothing or something other than it says, a screen that contradicts what they just did, a step they expected the app to take that it did not, or being stuck?

A goal and a visible wrong result make it `important`. Everything else that is real is a `nit`, and so is anything the user never sees: tests, docs, comments, logs, tooling.

Grade a `spec_conflict` as if the author's account were silent: that the author chose a behaviour does not make it right for the user, and does not make it wrong.

## The same bug next door

A defect seldom comes alone: the function beside it, the other caller, or the parallel handler for the next kind of item often has it too. For each report you confirmed, look once at those neighbours in the changed code for the same defect. When a neighbour has it and no report above covers it, trace it as you traced the others and add it to your answer as one more item, with a new `id` above the highest one here, `"extra": true`, and its own `file`, `line`, `summary` (two or three short sentences, then 'Fix:' and the change to make) and `failure_scenario`. Add nothing you did not trace.

## Answer

Write one JSON array to `{{OUT}}` with the Write tool, one item per report, then reply with the word `done`:

[{"id": 1, "verdict": "confirmed|spec_conflict|refuted|unsettled", "evidence": "path:line and what that line shows, for each step that settles it", "line": 123, "severity": "important|pre_existing|nit", "route": "the shortest ordinary steps to it", "goal": "what the user is trying to do, or null", "dup_of": null}]

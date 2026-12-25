# Bug reports to check

I just received these bug reports about the code change above. I'm not sure whether each one is real. Can you check them for me?

{{REPORTS}}

## Is it real

Check each report on its own against the code. Start where the report's scenario starts: find what puts the user on that screen or the code on that path (what renders the component, which condition or caller leads there), and check the scenario's starting state can exist. Then read the code the report names and follow the scenario step by step, through callers and callees, until it reaches the result the report describes or meets a line of code that stops it. Reading and tracing is full evidence. Where one command settles it (a pure function called with the report's values, an existing test), run it. Work in wide steps: open every file you need in one turn.

Judge whether the scenario can happen. Only code settles that; the author's account shows what was meant, and it can be wrong or out of date. Give each report one verdict:

- `confirmed`: you followed the scenario to the result.
- `spec_conflict`: you followed the scenario to the result, and the author's account calls that result intended, accepted or a known limitation.
- `refuted`: one specific line of code stops the scenario (a guard, a reset, a caller that never passes that value). The evidence must name that line as `path:line`.
- `unsettled`: none of the above.

When two reports describe the same defect, give both the same verdict and set `dup_of` on the weaker one to the other's id.

## Is it wrong

A scenario that happens is not yet a bug. For each report you followed to its result, write in `breaks` what the result goes against, as one of these, with the words or the `path:line`:

- data the user entered or had is lost, changed or computed wrong;
- what a label, message or screen says is untrue at that moment;
- a control does nothing, or something other than it says;
- the same action elsewhere in the code does it right, and this place skips a step;
- a rule in the repo's own documents (glossary, decision records, feature notes) or a promise in the author's account;
- the user or the run is stuck, crashes or fails.

Before you settle on one, look for the rule the behaviour comes from: search the glossary, the decision records and the comment beside the code for it. Set `breaks` to null when the result is a choice that works as those say, or when the fix would add something nobody promised: a confirmation, an undo, a hint, a second place to see or do the same thing, support for a value or a file nobody uses, a wider check.

Two results are wrong whatever a document or the author's account says about them: the user loses something they typed, logged or dictated, and a message that states something untrue.

## How much it matters

Grade every report you did not refute. `important` goes to a fixer who must repair it before the change ships. `pre_existing` becomes an issue. `nit` is recorded and waits. The user is whoever uses what the change ships: the person at the app, or for a script, a workflow, a deploy or a library, the person who runs it or calls it. Fill in these in order:

1. `pre_existing`: true when the version before the change does the same wrong thing. Open that version to tell.
2. `route`: the shortest ordinary way to hit it. The report's scenario may take a long or rare route to a bug that a shorter, plainer one also reaches: take the plainest route the code allows.
3. `goal`: what the user is trying to get done on that route, in a few words, such as "log the last set", "take back a removal", "start today's workout". A route has a goal when a user would take every step of it on purpose, up to the wrong result. Otherwise null.
4. `needs`: what the route depends on beyond opening the changed feature and using it, in a few words: a state left by an earlier step, a value, a delay, a failure. Null when nothing.
5. `often`: how often one regular user of the changed feature would meet it, given what `needs` says. `weekly` when it comes up in normal use. `monthly` when it takes a turn that people do take now and then: changing their mind, putting back what they removed, closing or leaving before something finishes, coming back to a screen they left open. `yearly` when it takes two such turns at once, a rare setup, an odd value or an exact timing. `never` when it takes another failure first, going against the instructions, or a value the controls cannot produce. For something that runs once, such as a deploy or a migration, judge it by the chance that this run meets it.
6. `sees`: what the user then sees that is wrong. Null when nobody sees it: tests, docs, comments, logs.
7. `data_loss`: true when it can lose or corrupt data already saved, on any route the code allows, however rare. What was still being typed, dictated or shown on a screen is not saved data.

## Answer

Reply with one JSON array and nothing else, one item per report:

[{"id": 1, "verdict": "confirmed|spec_conflict|refuted|unsettled", "evidence": "path:line and what that line shows, for each step that settles it", "line": 123, "dup_of": null, "breaks": "what the result goes against, or null", "pre_existing": false, "route": "the shortest ordinary steps to it", "goal": "what the user is trying to do, or null", "needs": "what the route depends on, or null", "often": "weekly|monthly|yearly|never", "sees": "the wrong thing the user sees, or null", "data_loss": false}]

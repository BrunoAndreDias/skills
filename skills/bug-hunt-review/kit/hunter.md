# Bug hunt: {{ANGLE}}

This change has bugs in {{ANGLE}} that its author missed. Find them.

## Where to hunt

{{LEADS}}

These bugs sit where changed code meets the code around it. For each changed function, follow the functions it calls and the places that call it.

Hunt by reading and tracing. A separate verifier checks every report after you, so report a bug as soon as you can name its trigger: the exact sequence of user actions or inputs, and what goes wrong at the end. A bug in code the change touches counts even when the change did not introduce it. A wrong result counts even where the author's account calls it intended, accepted or a known limitation: say plainly what goes wrong, and add that the account accepts it. This hunt is for behaviour: leave out comments, naming, style and test code.

The changed files and the ones they lean on most are above, whole, so most of the tracing needs no tool. Open another file only when a trace runs into it, and open all you need for a step in one turn. You have about {{TURNS}} turns of tool calls. When you reach that, finish the item in hand and report.

## Report

You are done when every item on your list has been walked through every case named above. Reply with one JSON object and nothing else:

{"walked": ["each item you listed and walked, by name"],
 "findings": [{"file": "path/from/repo/root", "line": 123,
   "summary": "Two or three short sentences. The problem as a user of the app sees it. Where it happens and what sets it off. Then 'Fix:' and the change to make.",
   "failure_scenario": "The shortest ordinary way to hit it: the fewest taps or inputs, using the app's own controls, that end in the wrong result. Name each step and the wrong result. A rarer route to the same bug goes after it, in one clause."}]}

Up to 5 findings, strongest first. A hunt over a change like this one normally ends with three or more. With fewer in hand, go back over the items you walked fastest before you reply.

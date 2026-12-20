# Bug hunt: {{ANGLE}}

This change has bugs in {{ANGLE}} that its author missed. Find them.

## The change

- `{{D}}/code.patch` is the diff of the source files. Read all of it first.
- `{{D}}/other.txt` lists the docs, tests and data files the change also touches. Open one only when a lead takes you there.
- {{WHERE}}
- The author's account of the change: {{SPEC}}. It tells you what was meant. A wrong result for the user is a bug to report even where this account calls it intended, accepted or a known limitation: say plainly what goes wrong, and add that the account accepts it.

## Where to hunt

{{LEADS}}

The changed places, by file, with the functions the diff's hunks sit in:

{{GROUND}}

These bugs sit where changed code meets code the diff does not show. For each changed function, open the functions it calls and the places that call it.

Hunt by reading and tracing. A separate verifier checks every report after you, so report a bug as soon as you can name its trigger: the exact sequence of user actions or inputs, and what goes wrong at the end. A bug in code the change touches counts even when the change did not introduce it. This hunt is for behaviour: leave out comments, naming, style and test code.

Work in wide steps: open every file you need for a step in one turn, and read whole files in place of slices. For a file the change adds whole, the patch is the file: do not open it again. You have about {{TURNS}} turns of tool calls. When you reach that, finish the item in hand and write the report.

## Report

You are done when every item on your list has been walked through every stage named above. Write one JSON object to `{{OUT}}` with the Write tool, then reply with the word `done` and the number of findings:

{"walked": ["each item you listed and walked, by name"],
 "findings": [{"file": "path/from/repo/root", "line": 123,
   "summary": "Two or three short sentences. The problem as a user of the app sees it. Where it happens and what sets it off. Then 'Fix:' and the change to make.",
   "failure_scenario": "The shortest ordinary way to hit it: the fewest taps or inputs, using the app's own controls, that end in the wrong result. Name each step and the wrong result. A rarer route to the same bug goes after it, in one clause."}]}

Up to 5 findings, strongest first. A hunt over a change like this one normally ends with three or more. With fewer in hand, go back over the stages of your list you walked fastest before you write.

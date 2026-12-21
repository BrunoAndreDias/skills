Review a code change for bugs and return the findings as JSON. Work offline, from the repo root.

You orchestrate. Subagents read the code and scripts carry their reports between them, so you never read the diff, the code or the reports yourself, and you never retype them. `D` below is the work directory that step 1 prints.

Every subagent is started with the Agent tool, `subagent_type: "general-purpose"`, `model: "{{AGENT_MODEL}}"`, `run_in_background: false`, and gets the one-line prompt given in its step, with `D` filled in, and nothing else. Subagents started together in one message run in parallel and their replies come back in that same turn, so there is nothing to wait for: set no timers and schedule no wakeups.

## 1. Prepare

Run `python3 "{{KIT}}/prep.py" "{{SPEC}}" {{DIFF_CMD}}`.

It prints `D` and the hunters. If it prints `EMPTY`, the review ends with `[]`. If it prints `ERROR` or exits nonzero, the review is unavailable: reply with that output and stop; do not return a findings array.

## 2. Hunt

Start one hunter per name printed, all in one message, each with `effort: "{{HUNTER_EFFORT}}"`. A hunter's prompt, for the hunter printed as `<key> = <angle>`:

```
This change has bugs in <angle> that its author missed. Find them. Your instructions are in D/hunt-<key>.md: read that file first and follow it.
```

Done when every hunter has replied.

## 3. Collect

Run `python3 "{{KIT}}/merge.py" "D"`. It prints the number of reports and the verifier batches. If it names a hunter whose report is missing or unreadable, start that hunter once more and run it again, once at most. If the message still names a hunter, reply with that message and stop; do not invent findings or return `[]`. If it prints `reports: 0`, run `python3 "{{KIT}}/final.py" "D"` and reply with the array it prints, copied unchanged into one fenced `json` block and nothing else, so the work directory is cleaned.

## 4. Verify

Start one verifier per batch printed, all in one message. A verifier's prompt:

```
I just received some bug reports about a code change. I'm not sure whether each one is real. Can you check them for me? The reports and the way to answer are in D/<batch file>: read that file first.
```

Done when every verifier has replied.

## 5. Output

Run `python3 "{{KIT}}/final.py" "D"`. If it names a missing or unreadable verdict file or missing verdicts, start that verifier once more and run it again, once at most. If the message still names a file (or prints `UNREADABLE`), reply with the message and stop; do not invent findings or return `[]`.

Your final message is the array it prints, copied unchanged into one fenced `json` block, and nothing else.

#!/usr/bin/env bash
# usage: review.sh <brief-file> <diff command...>
#   Run from the repo root. Prints the findings as a JSON array on stdout,
#   and the cost and run time on stderr.
#   example: review.sh /tmp/brief.md git diff origin/main...HEAD
#   env: BUGHUNT_MODEL (opus), BUGHUNT_EFFORT (medium),
#        BUGHUNT_AGENT_MODEL (sonnet), BUGHUNT_HUNTER_EFFORT (low).
set -euo pipefail
[ $# -ge 2 ] || { head -n 7 "$0" | tail -n +2 >&2; exit 2; }
[ -f "$1" ] && [ -r "$1" ] || { echo "ERROR: brief file not found or unreadable: $1" >&2; exit 2; }
skill=$(cd "$(dirname "$0")/.." && pwd)
brief=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); shift
diff=$(python3 -c 'import shlex,sys; print(shlex.join(sys.argv[1:]))' "$@")
model=${BUGHUNT_MODEL:-opus}
effort=${BUGHUNT_EFFORT:-medium}
agent_model=${BUGHUNT_AGENT_MODEL:-sonnet}
hunter_effort=${BUGHUNT_HUNTER_EFFORT:-low}
prompt=$(python3 -c '
import re, sys
path, kit, spec, diff, agent_model, hunter_effort = sys.argv[1:7]
vals = {"KIT": kit, "SPEC": spec, "DIFF_CMD": diff, "AGENT_MODEL": agent_model, "HUNTER_EFFORT": hunter_effort}
t = open(path).read()
sys.stdout.write(re.sub(r"\{\{(\w+)\}\}", lambda m: vals.get(m.group(1), m.group(0)), t))
' "$skill/prompt.md" "$skill/kit" "$brief" "$diff" "$agent_model" "$hunter_effort")
rc=0
out=$(claude -p "$prompt" --model "$model" --effort "$effort" --output-format json \
  --allowedTools "Agent" "Read" "Grep" "Glob" "Write" "Bash(python3:*)" "Bash(node:*)" "Bash(npx:*)" \
  "Bash(git diff:*)" "Bash(git show:*)" "Bash(git log:*)" "Bash(git rev-parse:*)" "Bash(git merge-base:*)" "Bash(git status:*)") || rc=$?
printf '%s' "$out" | python3 -c '
import sys, json, re
try:
    d = json.load(sys.stdin)
except Exception as e:
    sys.stderr.write("review returned unreadable JSON output: %s\n" % e); sys.exit(1)
if not isinstance(d, dict):
    sys.stderr.write("review returned unexpected output:\n" + str(d)[-2000:] + "\n"); sys.exit(1)
if d.get("is_error"):
    sys.stderr.write("review failed: " + str(d.get("result") or "")[-2000:] + "\n"); sys.exit(1)
r = d.get("result") or ""
m = re.search(r"```json\s*(.*?)```", r, re.S)
txt = m.group(1) if m else r
try:
    a = json.loads(txt)
except Exception:
    m = re.search(r"\[.*\]", r, re.S)
    try:
        a = json.loads(m.group(0)) if m else None
    except Exception:
        a = None
if not isinstance(a, list):
    sys.stderr.write("review returned no findings array:\n" + r[-2000:] + "\n"); sys.exit(1)
print(json.dumps(a, ensure_ascii=False, indent=1))
sys.stderr.write("review: %d findings, $%.2f, %ds\n" % (len(a), d.get("total_cost_usd") or 0, (d.get("duration_ms") or 0) // 1000))
' || exit 1
[ "$rc" -eq 0 ] || exit "$rc"

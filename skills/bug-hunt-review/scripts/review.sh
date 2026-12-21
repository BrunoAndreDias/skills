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
printf '%s' "$out" | RC="$rc" python3 -c '
import sys, json, re, os
rc = int(os.environ.get("RC", "0") or "0")
raw = sys.stdin.read()
try:
    d = json.loads(raw)
except Exception as e:
    if rc != 0:
        sys.stderr.write("review failed (exit %d): %s\n" % (rc, raw.strip()[-2000:])); sys.exit(1)
    sys.stderr.write("review returned unreadable JSON output: %s\n" % e); sys.exit(1)
if not isinstance(d, dict):
    if rc != 0:
        sys.stderr.write("review failed (exit %d): %s\n" % (rc, str(d)[-2000:])); sys.exit(1)
    sys.stderr.write("review returned unexpected output:\n" + str(d)[-2000:] + "\n"); sys.exit(1)
if rc != 0:
    sys.stderr.write("review failed (exit %d): %s\n" % (rc, str(d.get("result") or "")[-2000:])); sys.exit(1)
if d.get("is_error"):
    sys.stderr.write("review failed: " + str(d.get("result") or "")[-2000:] + "\n"); sys.exit(1)
r = d.get("result") or ""
m = re.search(r"```json\s*(.*?)```", r, re.S)
if m:
    try:
        a = json.loads(m.group(1))
    except Exception as e:
        sys.stderr.write("review returned invalid findings array: %s\n" % e); sys.exit(1)
else:
    try:
        a = json.loads(r.strip())
    except Exception as e:
        sys.stderr.write("review returned invalid findings array: %s\n" % e); sys.exit(1)
if not isinstance(a, list):
    sys.stderr.write("review returned invalid findings array: not a JSON array\n"); sys.exit(1)
keys = ("file", "line", "summary", "failure_scenario", "severity", "verdict")
for i, x in enumerate(a):
    if not isinstance(x, dict):
        sys.stderr.write("review returned invalid findings array: item %d is not an object\n" % i); sys.exit(1)
    missing = [k for k in keys if k not in x]
    if missing:
        sys.stderr.write("review returned invalid findings array: item %d missing keys %s\n" % (i, missing)); sys.exit(1)
    if x.get("severity") not in ("important", "pre_existing", "nit"):
        sys.stderr.write("review returned invalid findings array: item %d invalid severity %r\n" % (i, x.get("severity"))); sys.exit(1)
    if x.get("verdict") not in ("confirmed", "spec_conflict", "unsettled"):
        sys.stderr.write("review returned invalid findings array: item %d invalid verdict %r\n" % (i, x.get("verdict"))); sys.exit(1)
print(json.dumps(a, ensure_ascii=False, indent=1))
sys.stderr.write("review: %d findings, $%.2f, %ds\n" % (len(a), d.get("total_cost_usd") or 0, (d.get("duration_ms") or 0) // 1000))
' || exit 1
[ "$rc" -eq 0 ] || exit "$rc"

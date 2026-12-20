#!/usr/bin/env bash
# usage: review.sh <brief-file> <diff command...>
#   Run from the repo root. Prints the findings as a JSON array on stdout,
#   and the cost and run time on stderr.
#   example: review.sh /tmp/brief.md git diff origin/main...HEAD
set -euo pipefail
[ $# -ge 2 ] || { sed -n '2,5p' "$0" >&2; exit 2; }
skill=$(cd "$(dirname "$0")/.." && pwd)
brief=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); shift
diff="$*"
prompt=$(sed -e "s|{{KIT}}|$skill/kit|g" -e "s|{{SPEC}}|$brief|g" -e "s|{{DIFF_CMD}}|$diff|g" "$skill/prompt.md")
out=$(claude -p "$prompt" --model opus --effort medium --output-format json \
  --allowedTools "Agent" "Read" "Grep" "Glob" "Write" "Bash(python3:*)" "Bash(git:*)" "Bash(npx:*)" "Bash(node:*)")
printf '%s' "$out" | python3 -c '
import sys, json, re
d = json.load(sys.stdin)
r = d.get("result") or ""
m = re.search(r"```json\s*(.*?)```", r, re.S)
txt = m.group(1) if m else r
try:
    a = json.loads(txt)
except Exception:
    m = re.search(r"\[.*\]", r, re.S)
    a = json.loads(m.group(0)) if m else None
if a is None:
    sys.stderr.write("review returned no findings array:\n" + r[-2000:] + "\n"); sys.exit(1)
print(json.dumps(a, ensure_ascii=False, indent=1))
sys.stderr.write("review: %d findings, $%.2f, %ds\n" % (len(a), d.get("total_cost_usd", 0), d.get("duration_ms", 0) // 1000))
'

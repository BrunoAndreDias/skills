#!/usr/bin/env bash
# usage: review.sh <brief-file> <diff command...>
#   Run from the repo root. Prints the findings as a JSON array on stdout,
#   and the cost and run time on stderr.
#   example: review.sh /tmp/brief.md git diff origin/main...HEAD
set -euo pipefail
[ $# -ge 2 ] || { sed -n '2,5p' "$0" >&2; exit 2; }
exec python3 "$(cd "$(dirname "$0")/.." && pwd)/kit/review.py" "$@"

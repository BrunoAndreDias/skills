# Skills

My own Claude Code skills, as a private plugin.

| Skill | What it does |
|---|---|
| `bug-hunt-review` | Reviews a code change for bugs. Three Sonnet hunters are told the change has bugs and sent to find them; a neutral Sonnet verifier checks and grades each report; only bugs a user hits in ordinary use come back as `important`. Returns JSON. `BENCH.md` has how it was measured against `/code-review high`. |

## Install

```text
/plugin marketplace add BrunoAndreDias/skills
/plugin install bruno-skills@bruno-skills
```

The repo is private, so `gh auth` must be logged in on the machine.

## Run a skill's script directly

```bash
skills/bug-hunt-review/scripts/review.sh <brief-file> git diff origin/main...HEAD
```

home-repo keeps its own copy in `.agents/skills/bug-hunt-review/`, used by `task-lifecycle-claude`. Change the skill here or there, then copy it across.

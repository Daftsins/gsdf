---
description: Where the project is, and the next step (picks up a paused session too)
argument-hint: "[--next]"
effort: low
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

**1. Report.** Show `gsdf state` and `gsdf phase list`. If `.planning/continue-here.md` exists, a
session was paused: read it, compare its uncommitted list with `git status --porcelain`, say in at
most five lines where it left off and what's next, then delete the file (it is a memory, not a
measurement).

**2. Route on `gsdf next`.** Without `--next`, name the one command that comes next and stop:

| `gsdf next` | Say |
|---|---|
| `new-project` | "No project here yet: `/gsdf:new-project`." |
| `migrate` | "This project is in the old format." Show `gsdf migrate` (a dry run) and on the user's OK run `gsdf migrate --apply`. |
| `plan N` | "Next: `/gsdf:plan N`." With `gsdf cfg auto` on: "or `/gsdf:auto` builds the rest on its own." |
| `execute N` | "Next: `/gsdf:execute N`." |
| `iterate N` | "Phase N is built and waiting on you: tell me what to change, or say **approved**." Re-enter iterate mode as `/gsdf:iterate` does. |
| `blocked N` | Name the blocked plan (`gsdf plans N`): "`/gsdf:execute N` finishes it here; `/gsdf:plan N` if the plan itself is wrong." |
| `waiting N` | Say what it waits for (the line under `gsdf next`). |
| `milestone-done` | "Every phase is done. `/gsdf:progress --next` closes the milestone." |

**3. With `--next`, run it** in this session by following that command's file. For
`milestone-done`: ask once whether to close now (recommended: yes), then
`gsdf milestone close "<name>"`. It runs the full suite and archives only on a pass. `AGENT` lines are
checks for you or the user (a listen in a DAW): say what was seen. Then: "Milestone archived.
`/gsdf:new-project` roadmaps the next one."

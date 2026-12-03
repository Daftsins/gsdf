---
description: Restore a paused session from its handoff
effort: low
allowed-tools: [Bash, Read, Edit, Glob, Grep, AskUserQuestion]
---

**1. Position.** `gsdf state`. If `gsdf next` says `new-project` or `migrate`, route as
`/gsdf:progress` does and stop.

**2. Read `.planning/continue-here.md`** in full. None: "Nothing was paused," then route as
`/gsdf:progress` does and stop.

**3. Re-measure.** `git status --porcelain`, compared with the handoff's list. Say in one line
what changed since: the handoff is a memory, not a measurement.

**4. Restore** in at most six lines: where we are, what's left, the open fix if any, what's
uncommitted, the next action.

**5. Route on `gsdf next`, not on the handoff**, with `/gsdf:progress`'s table. `iterate N`:
re-enter iterate mode inline as `/gsdf:iterate` does.

**6. Delete the handoff** (`rm`, or `git rm` if tracked) and say so: a stale handoff would be
fed into every later `gsdf context`.

Nothing else runs without the user's go-ahead, except re-entering iterate mode.

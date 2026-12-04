---
description: Where the project is, and run the next step
argument-hint: "[--next]"
effort: low
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

**1. Report.** Run and show `gsdf state` and `gsdf phase list`. Don't read STATE.md, ROADMAP.md
or summaries yourself; the CLI is the state interface. If `gsdf check` exits 1, show its
problems too.

**2. Route on `gsdf next`.** Without `--next`, name the one command that comes next and stop:

| `gsdf next` | Say |
|---|---|
| `new-project` | "No project here yet: `/gsdf:new-project`." |
| `migrate` | "This project is in the old format." Run `gsdf migrate` (a dry run), show its list, and on the user's OK run `gsdf migrate --apply`. This one runs even without `--next`. |
| `plan N` | "Next: `/gsdf:discuss N` (optional), then `/gsdf:plan N`." With `gsdf cfg auto` on: "`/gsdf:auto` builds the rest on its own." |
| `execute N` | "Next: `/gsdf:execute N`." |
| `iterate N` | "Phase N is built and waiting on you: `/gsdf:iterate N`." |
| `blocked N` | Name the blocked plan from `gsdf plans N` and say: "A blocked plan means the plan was wrong: `/gsdf:plan N` re-plans it." Never route a blocked phase into iterate mode. |
| `waiting N` | Say what it waits for (the line under `gsdf next`): "Phase N starts once <project> phase M is approved; run `/gsdf:progress` there." |
| `milestone-done` | "Every phase is done. `/gsdf:progress --next` closes the milestone." |

**3. With `--next`, run it** in this session, by following that command's file.

For `milestone-done`, close it here, spawning nothing:
1. One question: close the milestone now? (Recommended: yes.)
2. Move `.planning/ROADMAP.md` and everything in `.planning/phases/` into
   `.planning/milestones/<milestone name>/` (`git mv` if `.planning/` is tracked, plain `mv`
   if not). Move, never delete. Check afterwards that ROADMAP.md is gone and `phases/` is empty.
3. Say: "Milestone archived. `/gsdf:new-project` roadmaps the next one."

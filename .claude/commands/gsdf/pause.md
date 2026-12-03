---
description: Save a handoff and stop — resume in a fresh session
effort: low
allowed-tools: [Bash, Write]
---

Works mid-task, including when the context warning says to stop now. Don't finish the current
edit first: record where it is.

**1. Measure.** `gsdf state` and `git status --porcelain` (copy it; truncate at 50 lines with
"+ N more"; never report a dirty tree as clean).

**2. Write `.planning/continue-here.md`**, the one path `gsdf context` reads. Under 40 lines,
for a Claude with no memory of this session:

```markdown
# Handoff — <date>
## Where we are
<phase, mode, what it's for, how far it got>
## Left
- <specific, in order; a half-done edit names the file and what's missing>
## Decisions this session
- <what was chosen, and the reason the diff won't show>
## Open fix
<the symptom and theory, if `gsdf state` shows an open fix; else "none">
## Uncommitted
<the git status list>
## Next action
<one specific first step: a file and a change>
```

**3. Commit nothing.** Pausing is not approving.

**4.** Three lines: where the handoff is, the next action, "Resume with `/gsdf:resume`."

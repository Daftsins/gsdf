---
description: Save a handoff and stop — pick up later with /gsdf:progress
effort: low
allowed-tools: [Bash, Write]
---

Record where things are; don't finish the current edit first.

`gsdf state` and `git status --porcelain` (copy it; at most 50 lines, then "+ N more"). Write
`.planning/continue-here.md`, under 30 lines, for a Claude with no memory of this session:

```markdown
# Handoff — <date>
## Where we are
<phase, mode, how far it got>
## Left
- <in order; a half-done edit names the file and what's missing>
## Decisions this session
- <what was chosen, and why, when the diff won't show it>
## Uncommitted
<the git status list>
## Next action
<one specific first step>
```

Commit nothing. Then two lines: where the handoff is, and "Pick up with `/gsdf:progress`."

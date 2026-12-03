---
description: One-off task outside the current phase, one commit
argument-hint: "\"<task>\""
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep]
---

Task: `$ARGUMENTS`

Small work that isn't part of a phase: a version string, a build flag, a rename. Not for
changes to the phase you're iterating on; that's iterate mode. No task given: ask what it is
and stop.

**1.** `gsdf quick <2–4 words>` creates `.planning/quick/NNN-slug/` and prints it.

**2. Do it inline**, under `gsdf rules`. A defect still needs its cause and a check that failed
first. Run the verify steps the change touches, then `gsdf rebuild` if the user will try it.

**3. Write `SUMMARY.md`** in that folder (`SUMMARY.template.md`, short): what changed, how it
was checked, what to try.

**4. Commit once**, unless `gsdf state` shows a phase in execute or iterate mode; then leave it
for that phase's commit and say so. The message is in the user's voice, as in `/gsdf:approve`:

```bash
gsdf commit-check "<msg>"
git add <the files you changed> .planning/quick/NNN-slug && git commit -m "<msg>"
```

Too big for one sitting: say so in one sentence and suggest `/gsdf:auto "<it>"`. Defects it
turns up go to `gsdf defer "<it>"`. Never touch phases or the roadmap.

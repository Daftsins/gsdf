---
description: Approve the phase — check, fresh-eyes review, one commit, advance
argument-hint: "[N]"
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, Agent, AskUserQuestion]
---

Phase: `$ARGUMENTS` (default: current)

**1. Check.** `gsdf next` should say `iterate N` (or the user named N); otherwise say where the
phase stands and stop. `gsdf phase start N approve`, then `gsdf verify N --plans`: the verify steps
for what changed plus every plan's own checks (not what passed on this tree already). A FAIL: "Not approved yet: <what failed>", `gsdf phase start N iterate`,
fix it as an iteration, then approve again. Copy its summary line into the report.

**2. Review** (when `gsdf cfg review` is on, the default). Spawn one `gsdf-reviewer` with the path
of the phase's `<id>-ITERATIONS.md` (from `gsdf phase dir N`). It reads the diff with fresh eyes
for patches that hide a cause. A finding that is clearly right: fix it (log it with
`gsdf iter log … --cause`). A judgement call: put it to the user with your recommendation. Then run
step 1 again. "No findings." is a fine answer.

**Plugins:** if `tuning/kept.txt` changed during the phase and its values aren't in the `kTuning` table
yet, ask once whether to keep them (recommended); keep = copy the rows in,
marked `// set by ear, <date>`, and run step 1 again. Then `gsdf rebuild --release` installs the
release build, which has no tuning controls.
With `gsdf cfg tune` set, first ask "Are you happy with how it sounds?" unless they just said so. On a yes:
`gsdf tune yes`, then the release. Never say yes for them. In `/gsdf:auto`, a phase that left the sound
alone is approved without a release.

**3. Advance.** `gsdf phase advance N`.

**4. Commit once.** Look first: `git status --porcelain`. Build output or dependencies in the list
(`build/`, `node_modules/`, `dist/`…) mean `.gitignore` is missing entries: stop and offer to add
them. Over ~60 files: show the list and get a yes.

The message is the user's voice: one line, lowercase plain words, what changed for a person, with
commas, no `type(scope):` prefix, never a co-author, Claude, AI or "generated with" line. Like `soft clipper in, smoothing times fixed so every glide takes as long as it says`.

```bash
gsdf commit-check "<msg>"     # fix the message until it passes
git add -A && git commit -m "<msg>"
```

**5. Report** in four lines: approved phase N with the commit hash; the verify summary; review
findings fixed or left; the next phase and "`/gsdf:plan <next>`". With `gsdf cfg auto` on and not
already inside `/gsdf:auto`: "Building the rest on my own." and run `/gsdf:auto`.

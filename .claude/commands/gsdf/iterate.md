---
description: Iterate on a built phase until it's right (also re-enters after /clear)
argument-hint: "[N]"
allowed-tools: [Bash, Read, Edit, Write, Glob, Grep, AskUserQuestion]
---

Phase: `$ARGUMENTS` (default: current)

**Re-entering:** `gsdf next` says `iterate N`; then `gsdf phase start N iterate`, show
`gsdf tryit N` and `gsdf iter list N`, and say: "Iterate mode, phase N. Tell me what to change. Say
**approved** when it's right."

## The loop

Edit directly. No plans, agents or commits until approve.

- **Check the smallest thing that proves the change:** the test next to what you touched (one file,
  a `ctest -R` filter), nothing for a comment or a string. Approve runs the verify steps.
- **`gsdf rebuild` before every "try it".** Never hand the user a command. Then one line: what
  changed, what to try.
- **Log each accepted change:** `gsdf iter log N "<what they wanted> → <what you did> [files]"`. A
  change is accepted when the user says so or moves on.
- **Rules the user states** ("always…", "from now on…"): `gsdf note "<the rule>"`.
- **A decision that changes a requirement or success criterion:** edit its wording in REQUIREMENTS.md or
  ROADMAP.md (keep ids and headings), then `gsdf check`. One that replaces a whole plan: that plan's SUMMARY gets
  `status: superseded`, naming the decision and the plan that replaces it.
- **Plugins, tuning by hand:** the installed build has a `tune · <name>` control per `kTuning` row, in the
  plugin window's tuning panel. Tell the user which ones to try. "Keep them": copy the rows from
  `tuning/kept.txt` into the table with `// set by ear, <date>`. "Warmer", "release longer": change
  the row yourself, rebuild, they listen.
- **With `gsdf cfg tune` set:** they change that file while it plays. Hand over with the last line of
  `gsdf rebuild`. Before you change it: `gsdf tune`. A line that is theirs changes only after asking.

## Something broken

A defect, not a preference:

1. **Reproduce.** If a quick check can show it, write it and see it fail. If only ears or
   eyes can, say what you'll listen or look for.
2. **Find the mechanism.** Trace the wrong value back to where it starts. One theory at a time.
3. **Fix it there,** then look for the same cause elsewhere (same helper, same pattern, other
   rates and inputs) and fix those too. Run the check: it passes now.
4. **Log it** with the cause: `gsdf iter log N "<symptom> → <fix> [files]" --cause "<the mechanism>"`.

Two tries that didn't cure it: stop patching that spot. Say what the attempts have in common,
re-read the design around it, and fix that, asking the user first if it changes what they asked for.

Never loosen a threshold, skip a test or rewrite an expected value to make a check pass, unless the
user agrees.

## Scope

New capability isn't iteration: say so in one sentence and offer `/gsdf:auto "<it>"` (a new phase),
`/gsdf:quick "<it>"` or `gsdf defer "<it>"`.

**"approved" / "looks good"** → `/gsdf:approve N`.

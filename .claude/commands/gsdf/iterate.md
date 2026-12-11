---
description: Re-enter iterate mode for a phase after /clear
argument-hint: "[N]"
allowed-tools: [Bash, Read, Edit, Write, Glob, Grep, AskUserQuestion]
---

Phase: `$ARGUMENTS` (default: current)

**Check.** `gsdf next` must say `iterate N`; otherwise say what state the phase is in and stop.
Then `gsdf phase start N iterate`, and show `gsdf tryit N` and `gsdf iter list N`. One line:
"Iterate mode, phase N, <k> changes so far. Tell me what to change. Say **approved** when it's
right."

## The loop

**Edit directly.** No plans, no subagents, no `/gsdf:quick`, no commits. The tree accumulates
until approve; `gsdf iter log` keeps a recoverable snapshot of each step.

**Check the smallest thing that proves the change**: tests next to what you touched
(one test binary, a `ctest -R` filter, one test file), or nothing for a comment or a string.
Never a whole suite or a whole `config.json` verify step: approve runs the steps for the areas
you touched, and the full suite runs at milestone close (or `gsdf verify --full`).

**Plugins:** sound changes by ear go through `/gsdf:tune N`.

**Rebuild before every "try it".** `gsdf rebuild` builds and installs. The user is never told to
run a command; a failed rebuild is yours to fix first. Then one line: what you did and what to
try. With `plain_language` on, no file names or jargon.

**Log each accepted change**: `gsdf iter log N "<what they wanted> → <what you did> [files]"`.
A change is accepted when the user says so or moves on without objecting. Don't ask "was that
right?".

**Rules the user states** ("always…", "from now on…"): `gsdf note "DECISION: <rule>"`.

## When the user reports something broken

A defect (it was supposed to work and doesn't), not a preference, goes through the fix gate. No
fix without the root cause:

1. **Reproduce.** Write a check that fails *because of* the bug: a command, or
   `agent:<what you hear or see>` when only the editor, an MCP tool or ears can show it.
   `gsdf fix start "<symptom>" --phase N --check "<cmd or agent:…>" --files a,b` (`file:function` in a big file; tests don't count)
   It refuses a check that already passes: write a better one.
2. **Find the mechanism.** Read the code and trace the bad value back to where it starts.
   Change one thing at a time to test a theory. "Seems" or "maybe" is not a cause yet.
3. **Fix at the source**, then look for the same cause elsewhere (same pattern, same shared
   code, other rates, hosts or inputs) and fix those too.
   Then run the tests next to what you changed, not the whole suite; approve runs that.
4. `gsdf fix done --cause "<the mechanism>" --family "<where else it could live, what you checked>"`
   It runs the check again; it must pass now. A check that was itself wrong: `gsdf fix check "<new>" --why "<what was wrong>"`
   (it must fail now). Not a defect after all: `gsdf fix abandon "<why>"`.

**Exit 3 from `gsdf fix start`** means this is the third fix in the same area this milestone: the design is
wrong, not the last patch. Stop. Show the user the earlier fixes, say what they have in common
and what single change would remove the whole class, and decide together. Then rerun
`gsdf fix start` with `--reviewed "<what you decided>"`.

Never loosen a threshold, skip a test or regenerate an expected file to make a check pass.
Protected files change only after the user agrees (`gsdf protect accept "<their reason>"`).

## Scope

New capability is not iteration. Say so in one sentence and offer `/gsdf:auto "<it>"` (a new
phase), `/gsdf:quick "<it>"`, or `gsdf defer "<it>"`. Ask only when two readings lead to
different edits.

Every 10 logged changes, say once: "Safe to `/clear` and `/gsdf:iterate N` if this gets slow."

**"approved" / "looks good, done"** → `/gsdf:approve N`.

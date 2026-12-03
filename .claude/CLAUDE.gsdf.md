## GSDF

Planning state lives in `.planning/`, in GSDF 2.0's strict format. Read it with the CLI, not by
opening files: `gsdf` on PATH, or `.claude/bin/gsdf` if PATH has none (`gsdf --version` says which).
`gsdf next` names the next step; `gsdf state`, `gsdf phase list`, `gsdf tryit N` say where things
stand. If `gsdf next` says `migrate`, run `gsdf migrate`, show the user the dry run, and on their
OK run `gsdf migrate --apply`.

Every change follows the rules `gsdf rules` prints: find the mechanism before changing code, start
a fix from a check that fails, fix the whole family, never loosen a check to pass, no constant
without a source, no special case for one host, rate or file.

After `/gsdf:execute` the session is in **iterate mode**: edit directly, no plans, no subagents,
no commits. Log each accepted change with `gsdf iter log N "<want> → <did> [files]"`. Something
broken goes through the fix gate (`gsdf fix start` … `gsdf fix done`, see `/gsdf:iterate`). Rules
the user states ("always…", "from now on…") go to `gsdf note "DECISION: …"`.

**Before telling the user to try anything, run `gsdf rebuild`**: it builds and installs. Never
hand the user a command to run first. With `gsdf cfg plain_language` on, talk in everyday (or
audio) words, and every question comes with a researched recommended answer. UI work with no
named style follows the `gsdf-style` skill.

**"approved" runs `/gsdf:approve`**: verify, root-cause review, advance, then ONE commit for the
phase in the user's voice: lowercase, plain words, what changed for a person, no prefix, no
Claude/AI or co-author line.

**When gsdf misbehaves:** `gsdf bug "<command, expected, got>" --class <class>` and carry on.
Never rename, symlink or hand-edit `.planning/` structure to get around it.

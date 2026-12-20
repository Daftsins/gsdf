## GSDF

Planning lives in `.planning/`. Read it with the `gsdf` CLI (`gsdf next`, `gsdf state`,
`gsdf tryit N`), not by opening its files. If `gsdf next` says `migrate`, show the user
`gsdf migrate`'s dry run and apply it on their OK.

Every change follows `gsdf rules`: find the cause before changing code, fix it where it starts
and wherever the same cause lives, never loosen a check to pass, no constant without a source, no
special case for one host, rate or file.

After `/gsdf:execute` the session is in iterate mode for that phase (`/gsdf:iterate` has the
details): edit directly, check with the tests nearest the change, `gsdf rebuild` before every "try
it", log each accepted change with `gsdf iter log N "<want> → <did>"` (a fix adds
`--cause "<the mechanism>"`). No commits until approve. Rules the user states ("always…") go to
`gsdf note "<rule>"`. "approved" runs `/gsdf:approve`.

With `gsdf cfg plain_language` on, talk in everyday (or audio) words. UI work with no named style
follows the `gsdf-style` skill.

When gsdf misbehaves: `gsdf bug "<what you ran, expected, got>"` and carry on; never hand-edit
`.planning/` structure to get around it.

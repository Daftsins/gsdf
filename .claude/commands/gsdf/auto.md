---
description: Build on its own — the rest of the roadmap, or one request
argument-hint: "[\"<request>\"]"
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, Agent, Skill, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

Typing this command is the go-ahead for everything below; `gsdf cfg auto` need not be on. The
normal commands do the work; this one removes the pauses between them.

**With a request**, say in one sentence which kind it is:
- **A correction to the phase in iterate mode:** do all of it under `/gsdf:iterate`'s rules
  (direct edits, `gsdf iter log`, the fix gate for defects), `gsdf rebuild`, then the handoff.
- **New capability:** if a phase is in iterate mode, approve it first (`/gsdf:approve`). Then
  spawn one `gsdf-planner` in mode `extend` with the request verbatim; it appends phases to the
  roadmap. Print each new phase in one line and run the loop.

**With no request:** a phase in iterate mode means "carry on": approve it, then run the loop.

**The loop.** Repeat `gsdf next`:

| `gsdf next` | do |
|---|---|
| `migrate` | stop: show the `gsdf migrate` dry run and ask for the OK, as `/gsdf:progress` does. |
| `plan N` | `/gsdf:plan N --auto`. Lint failing twice is a stop. |
| `execute N` | `/gsdf:execute N` steps 0–4 (verify fixed in place, at most two rounds; still failing is a stop). |
| then, a mockup phase | the one planned stop: open the mockups, "Pick one and tell me what to change. Say **approved** and I'll build the rest." End the turn. |
| then, another phase to come | `/gsdf:approve N` with no questions; review findings are fixed through the fix gate unless one needs the user's call, which is a stop. One line: "Phase N built and checked: <goal>." Loop. |
| then, the last phase | stay in iterate mode and give the handoff. Approving it is the user's call. |
| `blocked N` | stop. |
| `waiting N` | stop: say which other project's phase it waits for (the line under `gsdf next`). |
| `milestone-done` | the handoff, if this run built anything; the full suite (`gsdf milestone close`) is the user's call. |
| `new-project` | stop: "Start with `/gsdf:new-project`." |

**Stops:** the mockups, a check two fixes didn't cure, a blocked plan, a third fix in one area
(exit 3 needs the user), a protected file that would change, build output about to be committed.
At a stop: what happened in one sentence, the choices with a recommendation, and the phase stays
in iterate mode.

Never read SUMMARY files; `gsdf tryit` exists for that. After an approved phase, `/clear` and
`/gsdf:auto` picks up from `gsdf next`.

**The handoff.** `gsdf rebuild` first; if it fails, that is a stop. Then, from `gsdf tryit` for
each phase this run touched:

```
Built <phases>. Rebuilt and installed: <where to find it>.
What to try:
- <one action and what should happen>
Needs your eyes/ears:
- <the human-check items>
Tell me what to change, or say **approved**.
```

Then you are in iterate mode.

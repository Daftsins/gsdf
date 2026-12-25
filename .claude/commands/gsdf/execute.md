---
description: Build a phase's plans, check them, then enter iterate mode
argument-hint: "[N]"
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, Agent, Monitor, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

**1. Start.** `gsdf next` should say `execute N` (or the user named N); if not, say where the
phase stands and stop. Then `gsdf phase start N execute` and `gsdf lint N`. If lint
fails, show it and say "`/gsdf:plan N` fixes the plans."

**2. Build.** `gsdf plans N` lists the plans and their status; skip `complete` ones.
- **One plan to build** (the normal case): build it yourself, in this session, the way the
  `gsdf-executor` agent describes (read `~/.claude/agents/gsdf-executor.md` or
  `.claude/agents/gsdf-executor.md` once): each task, its check, then its SUMMARY.
- **Several:** `gsdf waves N` gives the order. Per wave, one `gsdf-executor` per plan, all in one
  message, each given only its PLAN.md path. Wait for the wave before the next. Record deferred
  items they report with `gsdf defer "<it>"`.

A plan that comes back `blocked` or `partial`: fix it here, in this session (you have the context),
then set its SUMMARY's `status:` to `complete` with a line on what you did.
Only if the plan itself is wrong: stop and say "`/gsdf:plan N`
re-plans it."

**3. Check.** `gsdf verify N` runs the verify steps for what changed. A FAIL is yours to fix;
then run it again. An `AGENT` line is a check for you to do (editor, MCP, screenshot) or to
ask the user about; say what you saw.

**4. Hand over.**

```bash
gsdf rebuild            # builds and installs; a failure is yours to fix first
gsdf phase start N iterate
gsdf tryit N
```

A plugin: say which `tune · <name>` controls the build has and what each changes, in sound words. With
`gsdf cfg tune` set, hand over with the last line of `gsdf rebuild` instead; before any change to that
file: `gsdf tune`.
A mockup phase: open each mockup in the browser, named A, B, C. A UI with a dev server: start it in
the background and open it. Print the `tryit` output and one line: "Iterate mode. Tell me what
to change. Say **approved** when it's right." From here follow `/gsdf:iterate`.

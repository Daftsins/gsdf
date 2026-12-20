---
description: The GSDF loop and its commands
effort: low
allowed-tools: [Bash]
---

Print this, and nothing else.

```
GSDF 3 — Get Shit Done Fast

  /gsdf:plan N  →  /gsdf:execute N  →  iterate  →  "approved"
  (asks only what     builds, checks,    you say what     fresh-eyes review,
   only you decide)   rebuilds           to change        one commit

  /gsdf:new-project     Any project: plugin, mac app, website or anything else.
  /gsdf:plan [N]        Break the phase into plans.
  /gsdf:execute [N]     Build them, check, rebuild, then iterate mode.
  /gsdf:iterate [N]     Back into iterate mode (after /clear).
  /gsdf:approve [N]     Check, review, one commit, next phase.
  /gsdf:quick "<task>"  A one-off job outside the phase, one commit.
  /gsdf:auto ["<ask>"]  Build on its own: the rest of the roadmap, or one request.
  /gsdf:progress        Where things stand (and picks up a paused session). --next runs it.
  /gsdf:pause           Write a handoff and stop.
  /gsdf:update          Install the newest GSDF.
  /gsdf:help            This.

  gsdf next | state | phase list    where things stand
  gsdf cfg [setting value]          settings: auto, plain language, review, rebuild, verify steps…
  gsdf rules                        the rules every change follows
  gsdf verify N                     run the checks (full logs in .planning/logs/)
  gsdf rebuild                      build and install, so "try it" never means "build it first"

Iterate mode is where the work happens: say what to change, it's edited, rebuilt, and you're told
what to try. Something broken is traced to its cause before it's fixed. Plugins are tuned by ear
the same way: say what you hear, the value changes, rebuild, listen.
```

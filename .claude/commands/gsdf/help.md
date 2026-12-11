---
description: The GSDF loop and its 15 commands
effort: low
allowed-tools: [Bash]
---

Print this, and nothing else.

```
GSDF 2.0 — Get Shit Done Fast

  /gsdf:discuss N → /gsdf:plan N → /gsdf:execute N → [iterate] → [tune] → "approved"
     optional        1 planner      1 agent per plan   inline      plugins: by ear   review + one commit

  /gsdf:new-project     Any project: plugin, mac app, website or anything else.
                        Researches first, asks with a recommendation, writes the roadmap.
  /gsdf:discuss [N]     A few questions with recommended answers. Writes the phase context.
  /gsdf:plan [N]        Break the phase into plans.
  /gsdf:execute [N]     Run the plans, check them, rebuild, then iterate mode.
  /gsdf:iterate [N]     Back into iterate mode after /clear.
  /gsdf:tune [N]        Plugins: tune the sound by ear, live, then bake it in.
  /gsdf:approve [N]     Verify, root-cause review, one commit, next phase.
  /gsdf:quick "<task>"  A one-off job outside the phase, one commit.
  /gsdf:progress        Where things stand. --next runs the next step.
  /gsdf:pause           Write a handoff and stop.
  /gsdf:resume          Pick up from the handoff.
  /gsdf:auto ["<ask>"]  Build on its own: the rest of the roadmap, or one request.
  /gsdf:cfg [k v]       Settings: auto, plain language, executor model, review, rebuild…
  /gsdf:update          Install the newest GSDF (the status line shows when there is one).
  /gsdf:help            This.

  gsdf next | state | phase list    where things stand
  gsdf rules                        the rules every change follows
  gsdf verify N                     run the checks (quiet; full logs in .planning/logs/)
  gsdf rebuild                      build and install, so "try it" never means "build it first"
  gsdf bugs                         GSDF bugs hit so far, grouped by cause
  gsdf <command> --help             usage for one command

Iterate mode is where the time goes: say what to change, it is edited, rebuilt, and you are
told what to try. Something broken is traced to its cause before it is fixed. Say "approved"
when it's right.

Hooks (`gsdf hook …`) guard secret files, warn when context runs low, print the next step at
session start, and check every commit message.
```

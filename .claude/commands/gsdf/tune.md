---
description: Tune a plugin's sound by ear, live, then bake the values in
argument-hint: "[N]"
allowed-tools: [Bash, Read, Edit, Write, Glob, Grep, Skill, AskUserQuestion]
---

Phase: `$ARGUMENTS` (default: current)

Plugin projects only: `gsdf tune` refuses any other. Say so and stop.

**Check.** `gsdf next` must say `iterate N`; otherwise say what state the phase is in and stop.

**Start.** `gsdf tune start N` builds and installs the dev build. Tell the owner to reload the
plugin once, in the CLAP or VST3 (an AU in Logic may not be allowed to read the file). If
`plugin.cpp` has no `kTuning` table, first mark the numbers worth tuning (the `gsdf-sdk` skill,
"Tuning values by ear"), then run `gsdf tune start N` again.

**The loop.** The owner says what they hear. Map it to values from the plugin's signal flow
(say which and why), then `gsdf tune set name=value…`. Report which moved, by how much, and
whether the plugin confirmed it; exit 3 means written but not heard: say so, never as done. When a move is accepted:
`gsdf tune log N "<heard> → <moved>"`.

**Versions.** `gsdf tune save <name>` keeps the playing values; `gsdf tune load <name>` plays
one back, for A/B. Switch when asked.

**Something broken** (a click, a refusal) is a defect, not a preference: use the fix gate as in
`/gsdf:iterate`.

**When they are happy.** `gsdf tune bake N` writes the values into `plugin.cpp` as constants,
marked `set by ear`. Then `gsdf rebuild` for the release. Say what was baked. A plugin whose
sound is a reference recording needs the owner's OK first. Then "approved" runs `/gsdf:approve N`.

Values reach a buyer only this way.

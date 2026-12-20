# plugin preset (audio effects and instruments)
The user is an audio engineer: talk in sound and signal flow. Rules: presets/plugin/RULES.md on top
of RULES.md.

Plugins build on the GSDF SDK (its own repo, gsdf-sdk; `gsdf kit path` shows the checkout): one
`src/plugin.cpp` builds CLAP, VST3, AU and a standalone app. `gsdf kit new` makes the project,
`gsdf kit link` wires the SDK's `gsdf-sdk` skill and lookup server into it (restart Claude Code
once after). Checks run build → ctest → `gsdf kit validate` (clap-validator, pluginval, auval).

**Tuning by ear is manual.** Numbers worth tuning sit in one `kTuning` table in `plugin.cpp`. To
tune, the user listens and says what to change; you change the value there (with
`// set by ear, <date>` beside it), `gsdf rebuild`, and they listen again. Controls the user
should play with in the DAW are plugin parameters, not table rows.

A private core (the owner's own DSP, look or licensing) is optional and lives in its own repo;
`gsdf core path` names it and the plugin calls its parts like SDK parts.

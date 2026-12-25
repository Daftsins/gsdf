# plugin preset (audio effects and instruments)
The user is an audio engineer: talk in sound and signal flow. Rules: presets/plugin/RULES.md on top
of RULES.md.

Plugins build on the GSDF SDK (its own repo, gsdf-sdk; `gsdf kit path` shows the checkout): one
`src/plugin.cpp` builds CLAP, VST3, AU and a standalone app. `gsdf kit new` makes the project,
`gsdf kit link` wires the SDK's `gsdf-sdk` skill and lookup server into it (restart Claude Code
once after). Checks run build → ctest → `gsdf kit validate` (clap-validator, pluginval, auval).

**Tuning by hand: the plugin is the bench.** Numbers worth tuning sit in one `kTuning` table in
`plugin.cpp` (opted in with `#define GSDF_TUNING_TABLE kTuning`). While a phase is open, `gsdf rebuild`
installs the *tuning build*: the same optimised plugin plus one control per table row, `tune · <name>`,
in the DAW's parameter list and in a tuning panel inside the plugin's own window, beside live readouts the
DSP publishes (`gsdf::TuningReadouts`: gain reduction, envelope, output peak; add the ones that help hear
what a row does). The user moves them while playing; every move is saved to
`tuning/kept.txt` beside `plugin.cpp`. "Keep them" means: copy those rows into the table with
`// set by ear, <date>`. The user can also just say what they hear and you change a row. Approve installs
the release build, which has none of the tuning controls. Controls a buyer plays with are plugin
parameters, not table rows.

**Or the sound is written in Tell** (github.com/Daftsins/tell, its page `plugin/README.md`): a small language
in plain words, in a file like `src/sound.tell`. The person changes it, saves, and hears it while the plugin
plays. Then `gsdf cfg tune src/sound.tell`: every `gsdf rebuild` ends with "ready to tune", their lines are
changed only after asking, and the release waits for their yes to that text. All other plugins use `kTuning`.

A private core (the owner's own DSP, look or licensing) is optional and lives in its own repo;
`gsdf core path` names it and the plugin calls its parts like SDK parts.

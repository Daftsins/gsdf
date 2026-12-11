# plugin preset (audio effects and instruments)
The user is an audio engineer: talk in sound and signal flow; every technical question comes with a
researched recommendation explained in those terms. Rules: presets/plugin/RULES.md (on top of RULES.md).

The plugin kit ships with GSDF: the GSDF SDK (our own, derived from the Sonore SDK, Apache-2.0) in
~/.claude/gsdf/plugin-kit, the validators, and `gsdf kit new|link|validate|install`. Checks run in
this order: build → ctest (offline render: no NaN/silence; audio-thread allocation audit) →
`gsdf kit validate` (clap-validator, pluginval --strictness-level 10, auval on macOS). When the
plugin models or matches another device, add reference measurements (transfer function, harmonic
sweep, step response) as verify steps.

**The kit's own help is the source for every SDK name.** `gsdf kit link` (and `gsdf kit new`) first set up what a build needs — Apple's developer tools, CMake, Node, the validators, pinned and verified — then put the kit's `gsdf-sdk` skill in `.claude/skills/` and its lookup server in `.mcp.json` (restart Claude Code once after linking). Every task that writes C++ or CMake follows that skill and looks names up with `mcp__gsdf-sdk__*`, or in the kit's `llms-full.txt` (beside `gsdf kit path`) when the server is not connected; `gsdf lint` refuses a plan that skips it.

**Tuning by ear.** A plugin marks the numbers worth tuning as rows of one `kTuning` table (`gsdf::TuningValue`, `<gsdf/tuning.h>`). The dev build (`GSDF_TUNING=ON`, started by `gsdf tune start`) hears `tuning/values.json` live; every other build is the constant and reads nothing. The plugin workflow is `execute → iterate → tune → approve`: `/gsdf:tune` moves values by ear, `gsdf tune bake` writes them into `plugin.cpp` with `// set by ear, <date>, tuning session N`, and `gsdf rebuild` installs the release.

**SDK first (rule P8).** The procedure is the `gsdf-sdk` skill's "Use what the SDK already does". Each requirement ends with `SDK: <piece>` or `SDK: none (searched: …)`, and each plan has a `## From the SDK` section filled from it; `gsdf lint` refuses a plan without it.

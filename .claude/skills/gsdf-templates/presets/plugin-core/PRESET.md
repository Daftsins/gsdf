# plugin-core preset — building a plugin maker's core

Follow CORE-BLUEPRINT.md (this folder): it defines the repos, the folders inside a core, their
contracts and the roadmap phases. The user is an audio engineer: talk in sound; research first;
every question has a recommended answer. Register the core when it exists:
`gsdf core set "<Name>" "<path>"`. Rules: RULES.md + presets/plugin/RULES.md + the blueprint's core rules.

**The kit's own help is the source for every SDK name.** `gsdf kit link` (and `gsdf kit new`) first set up what a build needs — Apple's developer tools, CMake, Node, the validators, pinned and verified — then put the kit's `gsdf-sdk` skill in `.claude/skills/` and its lookup server in `.mcp.json` (restart Claude Code once after linking). Every task that writes C++ or CMake follows that skill and looks names up with `mcp__gsdf-sdk__*`, or in the kit's `llms-full.txt` (beside `gsdf kit path`) when the server is not connected; `gsdf lint` refuses a plan that skips it.

**SDK first (rule P8).** The procedure is the `gsdf-sdk` skill's "Use what the SDK already does". Each requirement ends with `SDK: <piece>` or `SDK: none (searched: …)`, and each plan has a `## From the SDK` section filled from it; `gsdf lint` refuses a plan without it.

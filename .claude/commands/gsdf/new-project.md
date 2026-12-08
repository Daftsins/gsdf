---
description: Start any project — plugin, mac app, website or other — brief, requirements, roadmap
argument-hint: "[\"<what you want to build>\"] [--auto @file.md]"
allowed-tools: [Bash, Read, Write, Glob, Grep, WebSearch, WebFetch, Agent, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

One command for every kind of project. Research before asking; every question carries a
researched recommended answer, so "go with the recommendation" is always safe.

**1. Where are we?** `gsdf next`:
- `new-project` with no `.planning/`: a fresh start, go on.
- `new-project` with `.planning/` but no phases: a milestone was just closed. Skip `gsdf init`,
  keep PROJECT.md, and go to step 4 for the next milestone; in step 5 set the type with
  `gsdf cfg preset <type>` (it adds that preset's defaults and keeps what is set).
- `migrate`: an old project. Show the `gsdf migrate` dry run, and on the user's OK run
  `gsdf migrate --apply`. Then stop: "Set up. `/gsdf:progress` shows where it stands."
- anything else: "Already set up: `/gsdf:progress`." Stop. Never re-initialise.

**2. Work out the type** from the user's description and the repo:

| type | when | preset |
|---|---|---|
| audio plugin | an effect or instrument for a DAW | `plugin` |
| plugin core | the user's private backbone for all their plugins | `plugin-core` |
| mac app | a desktop app | `mac-app` |
| website | a site or web app | `website` |
| anything else | e.g. a game engine, a CLI, a library; its build rules live in its own repo | `generic` |

Ask only if it's genuinely unclear, with your best guess as the recommendation.

For a plugin, the user is an audio engineer who may not program: talk in sound, signal flow and
feel, and decide technical matters yourself. Plugins build on GSDF's plugin kit, a pinned and
patched copy of the Sonore SDK (`gsdf kit` shows it): one `src/plugin.cpp` builds CLAP, VST3,
AU and a standalone app. Ask whether it's an effect or an instrument (recommend from the
description).

**A plugin is one `src/plugin.cpp` on the SDK** (presets/plugin-core/CORE-BLUEPRINT.md): its stages
are the SDK's blocks (`<gsdf/blocks.h>`), and `tuning/current.gsdf` beside it is its effect chain at
the control defaults. The user tunes by ear in GSDF Bench and saves versions beside it; when they name
one, you apply it into `plugin.cpp` by the `gsdf-sdk` skill's "Tuning in the Bench" steps. The plugin
never reads a `.gsdf` and buyers get a built plugin, never a tuning or config file. Never add an
engine, a patch format or wrappers around SDK parts. A private core is optional: only when the
user has their own DSP (e.g. hardware modelling), look or licensing to keep from the public. If
`gsdf core` shows one, the plugin calls its parts like SDK parts; if the user wants one and has
none, set it up as its own project in a sibling folder with preset `plugin-core` and register it
(`gsdf core set "<Name>" --path <folder>`).

**3. Research.** Read what exists: README, build files, docs, tests, the folders. Look up on the
web what the user named (a reference plugin, a format, a framework). Note what you learned;
it's what the recommendations stand on.

**4. Ask, one question at a time**, 2–4 concrete options each, the first *(Recommended)* with a
one-line reason in the user's terms. First two:
- "Should I work on my own?" **Yes (Recommended):** you answer a few questions and pick a
  mockup, I build the rest. **No:** I stop after every phase.
- "How should I talk to you?" **Plain words (Recommended):** I decide the technical things.
  **Technical:** ask me about those too.

Then at most six about the goal, who uses it, must-haves, limits and what's out of scope. With
`--auto @file.md`: take everything from the file and ask nothing.

**5. Write it.**

```bash
gsdf init "<Project Name>" --preset <type>
gsdf cfg auto on|off
gsdf cfg plain_language on|off
```

For a new plugin, also: `gsdf kit new "<Name>" --dir . [--instrument] [--vendor "<company>"]`
then `gsdf kit link` (the kit's MCP server and skill for this project only, the validators as a
verify step; tell the user to restart Claude Code once so the MCP server loads). The preset
already sets build, test, validate and rebuild (which installs into the plug-in folders).

Fill PROJECT.md from the answers and the research (`## Existing codebase` from step 3). Give
`verify` the project's real build and test commands with `gsdf cfg verify.<step> "<command>"`
(or `gsdf cfg verify.<step> "agent: <what to check by eye or ear>"`), and the rebuild command with
`gsdf cfg rebuild "<builds and installs>"`; config.json itself is never edited by hand. Run
`gsdf rules` and keep its rules in mind.

**6. Spawn one `gsdf-planner`** in mode `roadmap`. Show the phases with goals and ask one
question: accept (recommended) or change. On a change, re-spawn once with it. `gsdf check` must
pass. Linked to the kit (`config.json` has `kit`): every requirement that builds something must
end with its `SDK:` line (rule P8, from the `gsdf-sdk` skill's "Use what the SDK already
does"); one missing is a re-spawn, not a hand edit.

**7.** One multi-select question: "Which phases do you want a say in? The rest I'll decide." Run
`/gsdf:discuss` for each pick. Then with `auto` on, run `/gsdf:auto`; with it off,
"Next: `/gsdf:plan <first phase>`."

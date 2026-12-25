---
description: Start any project — plugin, mac app, website or other — brief, requirements, roadmap
argument-hint: "[\"<what you want to build>\"] [--auto @file.md]"
allowed-tools: [Bash, Read, Write, Glob, Grep, WebSearch, WebFetch, Agent, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

Research before asking; every question carries a recommended answer that is safe to take.

**1. Where are we?** `gsdf next`:
- `new-project` with no `.planning/`: a fresh start.
- `new-project` with `.planning/` but no phases: a milestone was just closed. Keep PROJECT.md, skip
  `gsdf init`, and roadmap the next milestone.
- `migrate`: show the `gsdf migrate` dry run, and on the user's OK run `gsdf migrate --apply`; then
  "Set up. `/gsdf:progress` shows where it stands." and stop.
- anything else: "Already set up: `/gsdf:progress`." and stop.

**2. The type**, from the description and the repo: `plugin` (an effect or instrument for a DAW),
`mac-app`, `website`, or `generic` (anything else: an engine, a CLI, a library; its build rules live
in its repo). Ask only if it's unclear, your best guess recommended.

For a plugin the user is an audio engineer who may not program: talk in sound, signal flow and feel,
and decide technical matters yourself. Plugins are one `src/plugin.cpp` on the GSDF SDK
(`gsdf kit path`), built as CLAP, VST3, AU and standalone. Ask effect or instrument (recommend from
the description). Its sound may be written in Tell (see the plugin preset): they change it while it plays. A private core (`gsdf core status`): build on it too.

**3. Research.** Read what exists (README, build files, tests, folders); look up on the web what the
user named (a reference plugin, a format, a framework).

**4. Ask, one question at a time**, 2–4 options each, the first *(Recommended)* with a one-line
reason. First: "Should I work on my own?" (**Yes (Recommended):** you answer a few questions and pick
a mockup, I build the rest. **No:** I stop after every phase.) Then at most five about the goal, who
uses it, must-haves, limits and what's out. With `--auto @file.md`: take it from the file, ask
nothing.

**5. Write it.**

```bash
gsdf init "<Project Name>" --preset <type>
gsdf cfg auto on|off
```

A new plugin also gets `gsdf kit new "<Name>" --dir . [--instrument] [--vendor "<company>"]` and
`gsdf kit link` (tell the user to restart Claude Code once so the SDK's lookup server loads). The
preset already sets build, test, validate and rebuild. Sound in Tell: `gsdf cfg tune src/sound.tell`.

Fill PROJECT.md from the answers and the research. Set the real build and test commands with
`gsdf cfg verify.<step> "<command>"` (or `"agent: <what to check by eye or ear>"`) and the rebuild
with `gsdf cfg rebuild "<builds and installs>"`; never edit config.json by hand.

**6. Roadmap.** Spawn one `gsdf-planner` in mode `roadmap`. Show the phases with their goals and ask
once: accept (recommended) or change. On a change, re-spawn once with it. `gsdf check` must pass.
Then with `auto` on, run `/gsdf:auto`; otherwise "Next: `/gsdf:plan <first phase>`."

# GSDF — Get Shit Done Fast

A Claude Code workflow for building software in phases — audio plugins first, and also apps,
websites and anything else. You describe what you want in your own words; GSDF researches,
plans, builds, and then hands you something to **try**. You say what's wrong or what to change,
it fixes it on the spot, and when it's right you say **approved**.

```
/gsdf:new-project  →  /gsdf:discuss N  →  /gsdf:plan N  →  /gsdf:execute N  →  iterate  →  "approved"
 research, roadmap      optional questions   1 planner        1 executor per plan   you + Claude   verify, review, 1 commit
```

Version 2.0 is built around one idea: **projects made with GSDF must hold up in the long run.**
That means fixing causes, not symptoms — so the rules below are not advice, several of them are
enforced by the `gsdf` tool itself.

## Install — one command

```bash
curl -fsSL https://raw.githubusercontent.com/Daftsins/gsdf/main/install.sh | bash
```

That installs GSDF for every project **and the plugin kit** (below), including the plugin
validators. Needs macOS or Linux with `git` and `python3` (on a Mac: `xcode-select --install`);
plugin projects set up the rest themselves: the first `gsdf kit new` or `gsdf kit link` installs
pinned, checksum-verified CMake and Node into GSDF's own folder when the Mac has none (no Homebrew,
no admin password) and opens Apple's installer if its developer tools are missing. Restart Claude
Code, then `/gsdf:help`.

Already cloned it? `./install.sh --global`. Staying current: `gsdf update` (the status line shows
an arrow when a release is out).

A project started with GSDF 1.x or GSD: `gsdf next` will say `migrate`. Run `gsdf migrate` to see
exactly what it would change (nothing is touched), then `gsdf migrate --apply`. A git snapshot is
taken first.

## One command to start anything

`/gsdf:new-project` works out what you're making from how you describe it and picks a preset:

| preset | for | what it adds |
|---|---|---|
| `plugin` | audio effects and instruments | the plugin kit, plugin rules (measure, don't guess; prove it at every sample rate; real-time safety), validators |
| `mac-app` | desktop apps | build + install as the rebuild step, house UI style |
| `website` | sites, web apps, WordPress | build + local serve, visual checks at desktop and mobile width |
| `generic` | everything else (e.g. a game engine) | reads the project's own build rules from its repo |

In a plugin project GSDF assumes you are an audio engineer: it talks in sound and signal flow, not
code. Any technical question comes with a researched recommendation, so "go with the
recommendation" is always a safe answer. GSDF researches **before** it asks.

## The plugin kit

Plugins are GSDF's main focus, so the kit to build them ships with GSDF — no paid framework, and no
dependence on any outside website staying up.

- **The GSDF SDK**, GSDF's own plugin framework (Apache-2.0, free at any revenue), derived from the
  [Sonore SDK](https://github.com/SonorieAI/sonore-sdk) by Sonorie: one `src/plugin.cpp` builds
  **CLAP, VST3, AU, AUv3, LV2 and a standalone app**, with a large DSP library and a WebView or
  native UI. We own it outright: every fix lands here and reaches every plugin with `gsdf update`,
  after every format builds and validates on a real machine (`plugin-kit/`, `tests/test_sdk.sh`,
  `tests/test_kit.sh`).
- **Validators** — clap-validator, pluginval at strictness 10, and auval on macOS — run as one
  verify step: `gsdf kit validate`.
- **Dormant until needed**: app, website and other projects carry none of it. In a plugin project,
  `gsdf kit link` switches on the kit's lookup tools (an MCP server that lets Claude check real SDK
  names instead of guessing) and its skill, for that project only.

```
gsdf kit              what's installed           gsdf kit link        wire this project to the kit
gsdf kit new "Name"   start a plugin (--instrument)  gsdf kit validate    every validator on the build
gsdf kit tools        (re)download validators    gsdf kit install     copy the build into the plug-in folders
```

**Your own core.** Your first plugin starts by building your **core**: your private backbone for
every plugin you'll make — your DSP modules, the engine that wires them, the base GUI, session
safety (old DAW sessions always load), a licensing slot, and a simple **Dev Bench** plugin where you
patch modules and tune by ear, then export one file GSDF builds the release from. GSDF ships the
blueprint and the workflow, never anyone's core: yours stays private. The first plugin costs more;
every one after it reuses the core, so a fix or a new module reaches all of them (`gsdf core`).

`/gsdf:new-project` does all of this for you when you describe a plugin.

## The rules (`gsdf rules`)

1. Find the cause before changing code. **[enforced]**
2. Reproduce first: a fix starts from a check that fails because of the bug; a plan's checks must
   fail before its work starts. **[enforced]**
3. Fix the whole family of the bug, not the one case reported. **[enforced]**
4. A third fix in the same place stops patching: review the design with the user. **[enforced]**
5. Never loosen a check, skip a test or regenerate a golden file to make something pass.
   Protected files change only with your OK. **[enforced]**
6. No constant without a source. 7. No special case for one host, rate or file.
8. A check must be proven able to fail. 9. One fix, one place — shared problems are fixed in the
   shared core. 10. Build on what exists. 11. Honest summaries.

Plugins add: match a reference by **measuring how it works** (transfer function, harmonic sweep,
step response), never by tuning until it nulls; prove it at every sample rate, block size and level
it ships at; no free gain/delay fitting in comparisons.

## The commands

| command | does |
|---|---|
| `/gsdf:new-project` | research, questions with recommendations, roadmap |
| `/gsdf:discuss N` | lock a phase's decisions with a few concrete questions (optional) |
| `/gsdf:plan N` | one planner writes small, checkable plans |
| `/gsdf:execute N` | one executor per plan, in waves; each proves its checks fail first; no commits |
| `/gsdf:iterate N` | back into iterate mode after a break |
| `/gsdf:approve N` | verify, root-cause review, one commit, next phase |
| `/gsdf:auto` | build the rest of the roadmap on its own |
| `/gsdf:quick` | a one-off task outside the phases |
| `/gsdf:progress` | where things stand, and run the next step |
| `/gsdf:pause` / `/gsdf:resume` | hand off to a fresh session |
| `/gsdf:cfg` | settings · `/gsdf:update` · `/gsdf:help` |

## Iterate mode

After execute, GSDF rebuilds and installs the result (`gsdf rebuild` — you are never handed a
"run this first") and tells you what to try. Then you talk:

- *"the knob's too small"* → it changes it, rebuilds, tells you what to try, logs one line.
- *"the meter freezes when I bypass"* → that's a bug, so it goes through the **fix gate**: a check
  that reproduces it, the cause found and named, the family of the bug checked, the check passing.
- *"from now on…"* → recorded as a decision that outlives the phase.

No plans, no subagents, no commits while you iterate. **"approved"** verifies everything, runs a
review of the phase's changes for band-aids (special cases, unexplained numbers, loosened
checks), shows you what it found, then makes **one commit for the whole phase**, written the way you
write commit messages — plain words, no AI credit.

## Usage

GSDF is built to spend as little as possible: executors run on Sonnet (a stuck plan is retried on
Opus), start with only the tools they need, and every check prints one line — `PASS`, or the error
and the last lines — with the full log on disk. Planning, discussion and iteration stay on your
main model.

## The CLI

`gsdf` holds the state so the model doesn't have to guess it. The rules live in one place each:
`PhaseId` (what a phase number is), `route` (what happens next), `parse_plan` (the only reader of
plan text). The contract is [`docs/CORE-MODEL.md`](docs/CORE-MODEL.md). `gsdf --help` lists every
command; `gsdf <command> --help` explains one.

```
gsdf next            the next step              gsdf verify N        every check, quietly
gsdf state           where things stand         gsdf red 03-02       prove a plan's checks fail first
gsdf phase list      phases in roadmap order    gsdf fix start|done  the fix gate
gsdf check           structural problems        gsdf protect         never-loosen files
gsdf migrate         1.x → 2.0                  gsdf bug "<…>"       report a GSDF bug, carry on
```

Phase numbers are whatever you write — `2.1`, `20.10`, `20.2.1` — and their **order is the order in
ROADMAP.md**, never numeric. Four small hooks come with the install: a secret-file guard, the
commit rules, a low-context warning, and the next step printed when a session starts.

## Tests

```bash
python3 -m unittest tests/test_core.py tests/test_docs.py
bash tests/test_kit.sh      # builds a real plugin from the kit: every format, ctest, render, validators
GSDF_CORPUS=~/code python3 -m unittest tests.test_core.PlanParser.test_corpus   # every real plan under a folder
```

The tests cover classes of bugs, not single examples: every awkward phase id through every command,
one routing row per real-world scenario plus a random-state property test, plan-parser traps,
`--help`/bad flags never writing anything, and migration of messy 1.x projects.

## Working on GSDF itself

See [`SELF-HOSTING.md`](SELF-HOSTING.md). The 1.x build spec is kept for reference in
[`docs/GSDF-1.x-SPEC.md`](docs/GSDF-1.x-SPEC.md); the `legacy/gsdf-1.5` branch has 1.5 as it was.

## Credits

**GSDF was conceived and designed by [Daftsins](https://github.com/Daftsins).**

Descended from [get-shit-done](https://github.com/gsd-build/get-shit-done) by Lex Christopherson
and [gsd-core](https://github.com/open-gsd/gsd-core) by Open GSD, both MIT. No code is vendored
from either; the wording, formats and rules that are borrowed are itemised in `NOTICE.md`.

MIT.

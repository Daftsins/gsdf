# GSDF — Get Shit Done Fast

A Claude Code workflow for building software in phases — audio plugins first, and also apps,
websites and anything else. You describe what you want in your own words; GSDF plans it, builds it
and hands you something to **try**. You say what's wrong or what to change, it's fixed on the spot,
and when it's right you say **approved**.

```
/gsdf:new-project  →  /gsdf:plan N  →  /gsdf:execute N  →  iterate  →  "approved"
 research, roadmap     asks only what     builds, checks,     you + Claude    fresh-eyes review,
                       only you decide    rebuilds                            one commit
```

**GSDF 3** keeps what 1.x got right (a fast, simple loop) and what 2.x was for (fixing causes, not
symptoms), and drops what made 2.x slow: the command-line gates around every fix, the re-plan
loops, the separate tuning machinery. The rules are plain instructions now; one fresh-eyes reviewer
at approve checks that every fix removed its cause.

## Install — one command

```bash
curl -fsSL https://raw.githubusercontent.com/Daftsins/gsdf/main/install.sh | bash
```

That installs GSDF for every project and clones the [GSDF SDK](https://github.com/Daftsins/gsdf-sdk)
at the version this GSDF pins (`SDK_REF`), with the plugin validators. Needs macOS or Linux with
`git` and `python3` (on a Mac: `xcode-select --install`); plugin projects set up CMake and Node
themselves the first time. Restart Claude Code, then `/gsdf:help`.

Already cloned it? `./install.sh --global`. Staying current: `gsdf update` (GSDF and the SDK
together). A 1.x project: `gsdf next` says `migrate`; `gsdf migrate` shows what would change and
`gsdf migrate --apply` does it. A 2.x project needs nothing: 3.0 reads it as it is.

## One command to start anything

`/gsdf:new-project` works out what you're making and picks a preset:

| preset | for | what it adds |
|---|---|---|
| `plugin` | audio effects and instruments | the GSDF SDK, plugin rules (measure, don't guess; prove it at every sample rate; real-time safety), validators |
| `mac-app` | desktop apps | build + install as the rebuild step, house UI style |
| `website` | sites, web apps | build + local serve |
| `generic` | everything else (e.g. a game engine) | reads the project's own build rules from its repo |

In a plugin project GSDF assumes you're an audio engineer: it talks in sound and signal flow, and
every technical question comes with a researched recommendation.

## Plugins

Plugins build on the **GSDF SDK**, its own repo since 3.0 ([gsdf-sdk](https://github.com/Daftsins/gsdf-sdk),
Apache-2.0, derived from the [Sonore SDK](https://github.com/SonorieAI/sonore-sdk)): one
`src/plugin.cpp` builds CLAP, VST3, AU and a standalone app, with a large DSP library.

```
gsdf kit              what's installed              gsdf kit link        wire this project to the SDK
gsdf kit new "Name"   start a plugin (--instrument) gsdf kit validate    clap-validator, pluginval, auval
gsdf kit tools        (re)download validators       gsdf kit install     copy the build into the plug-in folders
```

**Tuned by ear, by hand.** The numbers worth tuning sit in one `kTuning` table in `plugin.cpp`.
You listen and say what you hear ("the release is too short"); Claude changes the value, marks it
`set by ear, <date>`, rebuilds, and you listen again.

**Or tuned in its own text.** A plugin's sound may be written in [Tell](https://github.com/Daftsins/tell), a
small language in plain words, so you can change it while it plays. With `gsdf cfg tune src/sound.tell` GSDF
stops when the plugin is ready to tune, asks before it changes a line of yours, and makes the release only
after your yes to that text (`gsdf tune`).

A private core (your own DSP, look or
licensing) is optional and lives in its own repo (`gsdf core`).

## The rules (`gsdf rules`)

Find the cause before changing code. Reproduce first when you can. Fix it where it starts and
everywhere the same cause lives. Two failed tries means step back, not a third patch. Never loosen
a check to pass. No constant without a source. No special case for one host, rate or file. Build
on what exists. Honest summaries.

Plugins add: match a reference by measuring how it works, never by fitting until it nulls; prove
it at every sample rate, block size and level it ships at; real-time safety; SDK first.

## The commands

| command | does |
|---|---|
| `/gsdf:new-project` | research, questions with recommendations, roadmap |
| `/gsdf:plan N` | asks only what only you can decide, then one planner writes the plans |
| `/gsdf:execute N` | builds them (one plan: in the session; several: in parallel), checks, rebuilds |
| `/gsdf:iterate N` | back into iterate mode after a break |
| `/gsdf:approve N` | checks, fresh-eyes review, one commit, next phase |
| `/gsdf:auto` | build the rest of the roadmap on its own |
| `/gsdf:quick` | a one-off task outside the phases |
| `/gsdf:progress` | where things stand, picks up a paused session |
| `/gsdf:pause` · `/gsdf:update` · `/gsdf:help` | |

## Iterate mode

After execute, GSDF rebuilds and installs the result (`gsdf rebuild`: you're never handed "run this
first") and tells you what to try. Then you talk:

- *"the knob's too small"* → changed, rebuilt, you're told what to try, one line logged.
- *"the meter freezes when I bypass"* → a bug: reproduced, traced to its cause, fixed where it starts
  and wherever the same cause lives, logged with the cause.
- *"from now on…"* → recorded as a decision that outlives the phase.

**"approved"** runs the checks, has a reviewer that didn't write the code look for patches that hide a
cause, then makes **one commit for the whole phase**, in your words: plain, no AI credit.

## The CLI

`gsdf` holds the state so the model doesn't guess it. The contract is
[`docs/CORE-MODEL.md`](docs/CORE-MODEL.md); `gsdf --help` lists every command.

```
gsdf next            the next step              gsdf verify N        the checks for what changed
gsdf state           where things stand         gsdf rebuild         build and install
gsdf phase list      phases in roadmap order    gsdf iter log N      log a change (--cause for a fix)
gsdf cfg             settings                   gsdf bug "<…>"       report a GSDF bug, carry on
```

Every check has a time limit and stops everything it started. A few small hooks come with
the install: a secret-file guard, the commit rules, the lines you tuned by hand, and the next step printed when
a session starts.

## Tests

```bash
python3 -m unittest tests/test_core.py tests/test_docs.py
```

The SDK's own suites (`tests/test_sdk.sh`, `tests/test_kit.sh`) live in the gsdf-sdk repo.

## Working on GSDF itself

See [`SELF-HOSTING.md`](SELF-HOSTING.md). The 1.x spec is kept in
[`docs/GSDF-1.x-SPEC.md`](docs/GSDF-1.x-SPEC.md).

## Credits

**GSDF was conceived and designed by [Daftsins](https://github.com/Daftsins).**

Descended from [get-shit-done](https://github.com/gsd-build/get-shit-done) by Lex Christopherson
and [gsd-core](https://github.com/open-gsd/gsd-core) by Open GSD, both MIT. No code is vendored
from either; the wording, formats and rules that are borrowed are itemised in `NOTICE.md`.

MIT.

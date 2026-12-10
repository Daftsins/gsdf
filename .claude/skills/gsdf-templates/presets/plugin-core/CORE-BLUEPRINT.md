# Core blueprint — what a plugin maker's private core is (and isn't)

**A plugin is one `src/plugin.cpp` on the GSDF SDK, the Sonore way.** The SDK already has the DSP
(written from the published papers, found with the `gsdf-sdk` lookup), every format, the UI routes,
MIDI and MPE. GSDF adds to the SDK, never a layer on top of it:

- **Tuning by ear with Claude, the default workflow.** The plugin's stages are the SDK's blocks
  (`<gsdf/blocks.h>`) wired as a `gsdf::BlockGraph`; the owner tunes by ear with Claude and the values
  end up as constants in `plugin.cpp`. No tuning file is shipped or read, and buyers get a built plugin
  like any other, never a tuning or config file.
- **Small optional SDK helpers** `plugin.cpp` may call: presets as readable files, click-free preset
  switching, delay compensation for parallel paths, old sessions and presets always open.

There is **no engine that runs the plugin, no patch format that describes the plugin, no wrapper per
SDK part**. `plugin.cpp` picks the DSP, wires it and names the controls. Anything general a plugin
needs goes into the SDK itself, so every plugin gets it.

## A private core is optional

Only a maker with parts they keep from the public needs one: their own DSP (including hardware and
plugin modelling), their look, their licensing. It is its own private repo
(e.g. `acmeCORE`), a GSDF project with preset `plugin-core`, registered once with
`gsdf core set "<Name>" <path>` (`gsdf core` shows it). Product plugins reach it by path and call its
parts **exactly like SDK parts**. A maker without private parts has no core: their plugins use the
SDK alone.

## Inside a core
| folder | holds | contract |
|---|---|---|
| `dsp/<name>.h` | one of the maker's own DSP parts (a modelled circuit, a tape stage) | the same shape as an SDK DSP part, real-time safe, its own tests and reference recordings (golden renders) as the alarm for any sound change |
| `look/` | the maker's look over the SDK's UI | one product colour per plugin |
| `licensing/` | the maker's licensing | never network calls on the audio thread; never blocks the window |

### How a core reaches plugins (the contract)
GSDF never names a core. The core folder (the `path` that `gsdf core set` records in
`~/.claude/gsdf/core.json`, or `GSDF_CORE_DIR` / `$GSDF_CORE_FILE` for a build) holds
`gsdf-core.cmake`, which:
- defines the INTERFACE target `gsdf_core`, its include folders (so `plugin.cpp` writes
  `#include <<core>/part.h>` like an SDK header); `gsdf_add_plugin` links it into every plugin.
A folder without `gsdf-core.cmake`, or one that defines no `gsdf_core`, stops the configure naming
the file. With no core registered nothing changes and everything builds on the SDK alone.

Core rules on top of RULES.md and presets/plugin/RULES.md: built from measurement and published
maths, not translated from old code; SDK first (P8, the `gsdf-sdk` skill's "Use what the SDK
already does"); a general piece goes into the SDK, not the core; nothing internal ships to buyers.

## Phases (the roadmap /gsdf:new-project proposes for a core)
1. **Skeleton** — repo layout, one own DSP part with tests and a reference recording, a test
   plugin (`plugin.cpp`) that calls it like an SDK part, the kit validators green, a leak check
   that keeps private names out of public repos.
2. **Own DSP** — the maker's parts, one at a time, each tuned by ear.
3. **Look** and 4. **Licensing** — only if the maker wants their own.

## The plugin workflow (every plugin, core or not)
Discuss its sound → `plugin.cpp` with SDK blocks (and the core's, if any) → tune by ear with
Claude → validate and ship.

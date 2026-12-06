# Core blueprint — what a plugin maker's private core is (and isn't)

**A plugin is one `src/plugin.cpp` on the GSDF SDK, the Sonore way.** The SDK already has the DSP
(written from the published papers, found with the `gsdf-sdk` lookup), every format, the UI routes,
MIDI and MPE. GSDF adds to the SDK, never a layer on top of it:

- **Tuning by ear, the default workflow.** The plugin's stages are the SDK's blocks
  (`<gsdf/blocks.h>`), and `<plugin dir>/tuning/current.gsdf` is its effect chain as `plugin.cpp` runs
  it with every control at its default. The owner opens it in **GSDF Bench**, moves settings and the
  order of blocks by ear, and saves versions beside it (notes in `<name>.extras.json`). Claude applies
  the version the owner names into `plugin.cpp` (the `gsdf-sdk` skill, "Tuning in the Bench") and a
  null check proves the plugin renders exactly like the Bench did. The shipped plugin never reads a
  `.gsdf`; nothing is baked in, and buyers get a built plugin like any other, never a tuning or config
  file.
- **Small optional SDK helpers** `plugin.cpp` may call: presets as readable files, click-free preset
  switching, delay compensation for parallel paths, old sessions and presets always open.

There is **no engine that runs the plugin, no patch format that describes the plugin, no wrapper per
SDK part**. `plugin.cpp` picks the DSP, wires it and names the controls. Anything general a plugin
needs goes into the SDK itself, so every plugin gets it.

## A private core is optional

Only a maker with parts they keep from the public needs one: their own DSP (including hardware and
plugin modelling), their Bench extras, their look, their licensing. It is its own private repo
(e.g. `acmeCORE`), a GSDF project with preset `plugin-core`, registered once with
`gsdf core set "<Name>" <path>` (`gsdf core` shows it). Product plugins reach it by path and call its
parts **exactly like SDK parts**. A maker without private parts has no core: their plugins use the
SDK alone.

## Inside a core
| folder | holds | contract |
|---|---|---|
| `dsp/<name>.h` | one of the maker's own DSP parts (a modelled circuit, a tape stage) | the same shape as an SDK DSP part, real-time safe, its own tests and reference recordings (golden renders) as the alarm for any sound change |
| `bench/` | the maker's Bench extras (capture, designers, extra views) and the core's own blocks | builds on the public Bench, never a separate tool |
| `look/` | the maker's look over the SDK's UI | one product colour per plugin |
| `licensing/` | the maker's licensing | never network calls on the audio thread; never blocks the window |

### How a core reaches plugins and the Bench (the contract)
GSDF never names a core. The core folder (the `path` that `gsdf core set` records in
`~/.claude/gsdf/core.json`, or `GSDF_CORE_DIR` / `$GSDF_CORE_FILE` for a build) holds
`gsdf-core.cmake`, which:
- defines the INTERFACE target `gsdf_core`, its include folders (so `plugin.cpp` writes
  `#include <<core>/part.h>` like an SDK header); `gsdf_add_plugin` links it into every plugin;
- may set `GSDF_CORE_BENCH_SOURCES` to `.cpp` files that call `gsdf::registerBlocks` (the core's
  blocks, in the Bench's block list) and `gsdf::registerBenchExtras` (its one Bench extra) from
  static initialisers; `gsdf_add_bench` compiles them into the Bench, the only way a private
  Bench's extras come in.
A folder without `gsdf-core.cmake`, or one that defines no `gsdf_core`, stops the configure naming
the file. With no core registered nothing changes and everything builds on the SDK alone.

Core rules on top of RULES.md and presets/plugin/RULES.md: built from measurement and published
maths, not translated from old code; SDK first (P8, the `gsdf-sdk` skill's "Use what the SDK
already does"); a general piece goes into the SDK, not the core; nothing internal ships to buyers.

## Phases (the roadmap /gsdf:new-project proposes for a core)
1. **Skeleton** — repo layout, one own DSP part with tests and a reference recording, a test
   plugin (`plugin.cpp`) that calls it like an SDK part, the kit validators green, a leak check
   that keeps private names out of public repos.
2. **Own DSP** — the maker's parts, one at a time, each tuned in the Bench.
3. **Look** and 4. **Licensing** — only if the maker wants their own.
5. **Bench extras** — only what the public Bench lacks for this maker.

## The plugin workflow (every plugin, core or not)
Discuss its sound → `plugin.cpp` with SDK blocks (and the core's, if any) and its
`tuning/current.gsdf` → tune by ear in GSDF Bench, save a version → Claude applies it into
`plugin.cpp` and refreshes `current.gsdf`, the null check passes → validate and ship.

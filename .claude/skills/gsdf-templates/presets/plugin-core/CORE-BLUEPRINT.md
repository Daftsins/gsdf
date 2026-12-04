# Core blueprint — how GSDF builds a plugin maker's own core

A **core** is one person's or company's private backbone for all their plugins: the DSP modules,
the engine that wires them, the base GUI, session safety and a licensing slot. GSDF ships this
blueprint, never a core's code. A user's first plugin starts by building their core; every plugin
after that reuses it, so a fix or a new module reaches every plugin.

## Repos
- **The core** — its own private repo (e.g. `acmeCORE`), a GSDF project with preset `plugin-core`.
  Registered once with `gsdf core set "<Name>" <path>`; `gsdf core` shows it.
- **Dev Bench** — its own plugin project built on the core (simple by default, see below).
- **Each product plugin** — its own plugin project built on the core.
All plugin projects reach the core and the SDK by path (`gsdf core`, `gsdf kit path`), and record
the core commit they last passed with. After the core changes, a plugin's render-compare and
session tests must pass again before it ships.

## Inside a core
| folder | holds | contract |
|---|---|---|
| `modules/<name>/v<N>/` | one DSP block (a filter, a tape stage, a compressor) | prepare / process / reset / latency / parameter table; real-time safe; its own tests and golden renders; a **bug fix** stays in vN, a **sound change** is v(N+1) |
| `engine/` | the patch: modules + wiring + tuned values → a running graph | latency (PDC) computed from modules; a feedback loop must contain an explicit delay module (never inserted silently); parallel paths delay-aligned |
| `patch format` | ONE file per plugin (`<plugin>.patch.jsonc`, commented JSON): modules and versions, wiring, parameters, tuned values, macro curves, UI layout | parameter ids are append-only; the release build compiles only the modules the file names |
| `gui/` | the base GUI (GSDF style guide, plugin half) over the SDK's WebView bridge | one product colour per plugin; the style guide's components, not new ones |
| `session/` | state versioning + saved-session fixtures from every shipped version | a new version loads every older session; never remove, reorder or re-range a parameter |
| `licensing/` | the licensing **slot**: an interface the plugin asks "licensed? trial? expired?" | default implementation = free (always licensed); a company plugs its own in; never network calls on the audio thread |

Core rules on top of RULES.md and presets/plugin/RULES.md: modules are built from measurement and
published maths, not translated from old code; prefer modules the SDK already ships (`gsdf kit`
lookup tools) and wrap them; one module, one place.

## Phases (the roadmap /gsdf:new-project proposes for a core)
1. **Skeleton** — repo layout, one real module (e.g. a gain or a filter from the SDK), a test plugin
   that builds from the core, session-safety tests, the kit validators green.
2. **Engine and patch file** — patch file → graph → audio; PDC; release build from one file that
   compiles only the modules it uses; render-compare tests.
3. **Base GUI** — the style guide's plugin half on the WebView bridge, bound to patch parameters.
4. **Dev Bench** (its own plugin project) — load a patch, list the core's modules, patch and tune
   by ear with live parameter changes, export the one file. Simple by design.
5. **Licensing slot** — the interface and the free default; a company's own licensing goes here.
Then the first product plugin: discuss its sound, tune it in Dev Bench, export, and GSDF builds the
release from the file.

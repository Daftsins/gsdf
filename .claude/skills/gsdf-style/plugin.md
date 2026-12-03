# GSDF Style Guide by Daftsins — plugins

The look for an audio-plugin GUI (a WebView UI over any plugin framework) whose project names no other style.
The code in `assets/plugin/` is the spec; this page says how to use it. Look at
`assets/plugin/reference-mockup.png` first (a tape demo) — that is the target — and open
`reference-mockup.html` to see the signal move and the glass refract.

## 1. Identity

A Max/MSP patch on pure black. Bone 1px lines draw everything: the frame, the boxes, the bars,
the wires. Words are small and lowercase (Mluvka); numbers are mono (Azeret). Hierarchy comes from
weight and position, not colour: everything is bone, secondary words dim. **One product colour**
marks what is live — the thing under the pointer, the one being dragged, the selected one, the
signal. Corners are sharp; nothing has a gradient, a shadow, a glow or a texture. The only thing
that moves is the sound. The only thing that is glossy is the flex, if the product chose glass.
The panel **explains itself**: every control writes what it does in the footer hint line.

## 2. Files to copy, and where

| From `assets/plugin/` | To `ui/src/` | Notes |
|---|---|---|
| `tokens.css` | `index.css` | :root tokens + @font-face. Change only `--color-product` (and the panel size). |
| `base.css` | top of `App.css` | resets, canvas + outer frame, `.sec`, `.row/.stack/.pad`, `.btn`, `.select`, type helpers |
| `fonts/*.woff2`, `fonts/OFL.txt` | `assets/fonts/` | Mluvka + Azeret Mono, OFL-1.1; ship `OFL.txt`, list both in third-party notices |
| `components/*` | `components/` | each `.tsx` imports its own `.css`; `hint-core.ts` + `Hint.tsx` are one unit, `glass-core.ts` + `GlassLens.tsx` too |
| `icons/*` | `icons/` | `pixel-icons.ts`, `Icon.tsx`, `MusicText.tsx` |
| `../check-colour.mjs` | (run it, don't ship it) | checks the product colour |

`main.tsx` must `import './index.css'` **before** `import App from './App'`, or tokens and fonts
are never bundled and the UI silently falls back to system fonts. Fonts are bundled, never
fetched: a plugin runs offline.

Components are bridge-agnostic: continuous controls take a normalised `value` (0..1) plus
`onBegin / onChange / onEnd`; wire them to `beginGesture / setParam / endGesture`. `onChange`
fires at most once per frame; if the bridge still floods, pass `commitOnly`. Repaint from the host
value when not dragging, so automation shows. Live data (`getLevel`, `getPoints`) is polled at
`--meter-hz` and stops when the editor is hidden.

## 3. Colour

Read `tokens.css`; it is commented line by line.

- **Primitives:** `--color-bg #000000`, `--color-bone #E8E4DA`, `--color-product` (the ONE line a
  product changes), and the reserved `--color-rec #FF453A` (record, clip, destructive) and
  `--color-sync #5BD68C` (synced, ok). The ground is flat black — no grain, noise or texture.
- **The bone ladder**, pre-composited on black: `--ink-text` (1.0: words, values, every structural
  line), `--ink-dim` (0.60: hint sentences, units, wire labels, secondary words), `--ink-rule`
  (0.40: disabled only), `--ink-line` (0.24: section rules, scope grids, unlit meter cells),
  `--ink-hair` (0.13: rarely needed). Never `opacity` on text — pick a step.
- **The product colour = `--ink-live`**, used for: hover, drag, selected rows, the "on" state of a
  latched button (`.btn.on`), a lit cell, live signal (wires, scope lines, the hot end of a meter),
  the one big readout, and the product's **one hero bar** (`BarSlider hero`). Never for labels,
  sections or sentences at rest. Text on it is black.
- **Two kinds of "chosen":** a choice among siblings (a tab, a segment, a pressed toggle) is a
  **bone fill with a slanted bottom-right corner**; a live / on state is a **product-colour fill**.
- **Choosing the product colour:** any hue the user likes that passes
  `node assets/check-colour.mjs '#hex'` (contrast ≥ 4.5:1 on black, not a grey, not near bone; it
  warns when close to a reserved colour). Known: tape demo `#E8A33B`, Moss `#E8892B`, acme
  `#DA4E2F`. A raw hex outside `tokens.css` is a bug.

## 4. Type

- `--font-word` **Mluvka** (Fungi Type, CZ) for every word: names, labels, sections, buttons,
  tabs, hints. **Lowercase**, weight 450; the product name 700 at `--text-name` (13px).
- `--font-num` **Azeret Mono** (Displaay, Prague) for every number, unit, code, date and readout.
  Units after a space: `52 %`, `90 Hz`, `+4.5 dB`, `120 ms`. The unit may be dim (`.unit`), never the number.
- Scale (px): xs 9 · sm 10 (values) · **md 11 (the panel size)** · name 13 · lg 18 · xl 30.
  One `--text-xl` readout (Azeret 300, product colour) per screen at most (`BigReadout`).
- **Case that carries meaning stays as written** — chord names (Cm7 ≠ CM7), roman numerals, dB, Hz.
  Music text goes through `icons/MusicText.tsx` (drawn accidentals).

## 5. Layout and window

- **The quiet frame**, top to bottom: `Header` (32px) · `TabBar` (optional) · `.body` · `Footer`
  (22px hint line). The canvas draws the outer 1px bone frame.
- **The body is one column of sections.** Each section is a `.sec` label with a rule to the edge,
  then its content inset by `--space-3` (10px): a Patch, a Window, a `.stack` of bars, a `.row` of
  segments and number boxes. Two columns (`.cols`, split by a bone line) only when the panel is wide.
- **Window: as small as fits.** No fixed size. The reference is 420×520; grow only when content
  needs it; an **existing plugin keeps its size**. `PluginCanvas` scales the panel as one piece.
  Keep `CANVAS_W/H`, `--panel-w/h` and the editor's base size in step. No vw/vh inside.
- **Density:** 18px control rows, 20px buttons, 12px bars. If it doesn't fit, add a tab — don't
  shrink the type.

## 6. Components

| Component | File | Use and states |
|---|---|---|
| **Header** | `Header.tsx` | the quiet frame's top: mark (Daftsins / Moss SVG, `fill=currentColor`), lowercase name, preset box ▾ (opens `PresetMenu`), ≡ menu (version at its foot). Nothing else. |
| **Footer** | `Footer.tsx` | the hint line. `idle` text when nothing is hovered. |
| **TabBar** | `TabBar.tsx` | separate 1px boxes under the header; active = bone fill + slanted corner. Modes and surfaces live here, never in the header. |
| **BarSlider** | `BarSlider.tsx` | **the** amount control: `label [outlined box with bone fill] value`. Press jumps, Shift fine, double-click resets, wheel steps. `bipolar` fills from a centre line; `hero` rests in the product colour (one per product). |
| **NumberBox** | `NumberBox.tsx` | the Max number box for exact values (time, count, BPM, xyz): drag up/down, Shift fine, wheel, double-click resets. `prefix` puts a dim x/y/z inside. |
| **Segment / Toggle** | `Segment.tsx` | separate boxes 4px apart; chosen = bone fill + slanted corner. Each option carries its own hint. Toggle = one `.btn`. |
| **Patch** | `Patch.tsx` | nodes + curved wires: the signal path. `on` fills a node's circle in the product colour; wire labels in Azeret; with `getLevel` the wires brighten with the signal. Nodes may be clickable. |
| **Window** | `Window.tsx` | 1px box + bone title strip (title, live status in Azeret) for any picture: scope, spectrum, photo, 3D view. `.fill` takes the free height. |
| **List** | `List.tsx` | rows with a 7px square tag and an Azeret code; hover/selected = the row turns the product colour. Up/Down keys. |
| **KeyValue** | `KeyValue.tsx` | dim key, bone value (Azeret or any node). |
| **CellRow** | `CellRow.tsx` | what is running: boxed cells with codes; lit = product colour; off = struck through (the hint says why). |
| **Pips** | `Pips.tsx` | a stepped meter / control of small boxes. |
| **Meter, Readout, BigReadout** | `Meter.tsx` | boxed-cell canvas meter (top fifth in the product colour, clip in `--color-rec`); one big Azeret readout. |
| **Badge** | `Badge.tsx` | small state word: dim outline, or product-colour fill when on. |
| **IconButton, `.btn`** | `IconButton.tsx`, `base.css` | 1px boxes; hover = product colour; pressed = bone fill; `.on` = product colour fill; `.btn--rec.on` = record red. |
| **Modal** | `Modal.tsx` | solid black over the canvas, a Window-style dialog; the confirm button is the only filled one. |
| **Knob** | `Knob.tsx` | **opt-in only** (the user asked for knobs by name): a hairline dial, value under it. |
| **PluginCanvas** | `PluginCanvas.tsx` | stage, scale, outer frame, HintProvider. |
| Flex | `GlassLens.tsx`, `LineScope.tsx`, Window + `<img>` | see §9. |

Continuous = `BarSlider` (amounts) or `NumberBox` (exact). Stepped = `Segment`, `Pips`, or a
`BarSlider`/`NumberBox` with `steps` (one wheel notch = one step).

## 7. Hints — every control announces itself

`PluginCanvas` mounts a `HintProvider`; the `Footer` shows it. Hovering or focusing any control
writes **`name · value  one plain sentence`** in the footer: the name in bone, the live value in
Azeret, the sentence dim. Sliders keep the line through a drag. Choices hint the **option under
the pointer**. Disabled things say why. Wire it with `hint` props or `useHint()` on your own
element. Write hints lowercase, short, concrete, about the sound, no UI jargon.

## 8. Icons

`icons/pixel-icons.ts`: 10×10 one-bit glyphs drawn as lines (ours). Render at 10 or 20px,
`currentColor`. Draw new ones on the grid; never import an icon library, emoji or unicode arrows.
Icons are optional on buttons, toggles and tabs (a word is usually enough); never before slider
labels or section words.

## 9. The flex — one per product (ask)

During discuss, ask: "Which flex should this plugin have? (a) liquid glass over a picture, (b) a
photo window, (c) a line visualizer, (d) none." Recommend (d) for utilities. Never add one unasked,
never two.

- **Liquid glass** — `GlassLens.tsx` over a canvas or `<img>` inside a Window. The optics are
  `glass-core.ts`: a capsule that bends the picture strongly at its rim, stays clear and slightly
  magnified in the middle, splits colour only at the rim, and catches light on the edge facing the
  top-left. Draggable; `onMove` lets the position mean something (a band, a time). It is the ONLY
  rounded, glossy thing in the style. Never imitate it with CSS blur, gradients or shadows.
- **Photo window** — `<Window title="hřebeny, 05:40"><img/></Window>`: a field-recording or
  location photo, edge to edge, in its own colours. Images must be the user's, public domain, or licensed.
- **Line visualizer** — `LineScope.tsx` in a Window: scope or spectrum, grid in `--ink-line`, the
  line in the product colour. No fills under curves, no glow.

## 10. Motion

The chrome never animates: hover, press, tabs, menus, panels opening — all instant. Only signal
moves: wires (`Patch getLevel`), scopes, meters, the flex. Redraw at `--meter-hz` (30); stop when
hidden. No springs, slides, fades, blinking or spinners.

## 11. Don'ts

- No raw hex outside `tokens.css`; no `opacity` on text; no `--ink-rule`/`--ink-line` for readable text.
- No second product colour; no product colour on resting labels or sections; no white.
- No outlines-with-offset, washes or glows for hover/selection — the control's own lines change colour.
- No border-radius (glass excepted), shadows, gradients, blur, texture.
- No uppercase words (meaningful case excepted). No fonts but Mluvka and Azeret; no CDN.
- No knobs unless asked. No mode buttons, codes, versions or bypass in the header.
- No animation in the chrome. No control without a hint. No window bigger than the content needs.

## 12. Starting a new plugin

1. Copy the files in §2; import `index.css` first in `main.tsx`.
2. Ask for the product colour; run `check-colour.mjs` on it; put it in `--color-product`.
3. Ask which flex (§9).
4. List the controls; group them into sections; decide tabs and the smallest window that fits.
5. Compose `PluginCanvas` → `Header` → `TabBar`? → `.body` of sections → `Footer`, from the
   components only (`reference-mockup.tsx` is a complete composition). Write a hint for every control.
6. Screenshot at the design size, scale 2 (`"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars --force-device-scale-factor=2 --virtual-time-budget=3000 --window-size=W,H --screenshot=out.png <url>`), once plain and once with a hint showing; put it next to `reference-mockup.png`; run `checklist-plugin.md`, fix, repeat — then show the user.

Rebuilding the reference: bundle `reference-mockup.tsx` with esbuild (`--bundle --loader:.woff2=dataurl`)
after copying `tokens.css` → `index.css` and `base.css` + the mockup's App.css comment → `App.css`,
then inline the JS and CSS into one HTML file.

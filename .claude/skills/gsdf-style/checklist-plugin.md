# Plugin UI checklist — GSDF Style Guide by Daftsins

Run this against your OWN screenshots (design size, device scale 2 — one plain, one with a hint
showing) and the source, before showing the user. Every line is pass/fail. Any fail: fix,
re-shoot, re-run. Report the result as `checklist: N/N pass` and name anything you deliberately
waived and why.

## A. Source checks (run the commands)

From `ui/src/`:

- [ ] **No raw colour outside tokens.** `grep -rnE '#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(' --include='*.css' . | grep -v 'index.css:'` prints nothing.
- [ ] **No raw colour in TSX.** `grep -rnE "(color|background|fill|stroke)[\"']?\s*[:=]\s*[\"']#" --include='*.tsx' .` prints nothing (the mark SVG uses `currentColor`).
- [ ] **One product colour.** `grep -n 'color-product' index.css` shows one definition, and `node check-colour.mjs '<that hex>'` prints `ok`.
- [ ] **No opacity on text.** `grep -rn 'opacity' --include='*.css' .` hits only non-text fills (an activity cell), never a label/value or its ancestor.
- [ ] **No texture.** `grep -rniE 'grain|noise|speck|feTurbulence' --include='*.css' --include='*.tsx' --include='*.ts' .` hits nothing.
- [ ] **No radii, shadows, gradients, blur, backdrop-filter.** `grep -rnE 'border-radius:\s*[1-9]|box-shadow|gradient\(|blur\(|backdrop-filter' --include='*.css' .` hits nothing except `border-radius: 50%` on patch-node circles.
- [ ] **No transitions or animations in the chrome.** `grep -rnE 'transition|animation|@keyframes' --include='*.css' .` prints nothing.
- [ ] **Type scale and faces only.** `grep -rnE 'font-size:\s*[0-9]' --include='*.css' .` prints nothing; `grep -rnE "font-family:\s*['\"]" --include='*.css' . | grep -v index.css` prints nothing.
- [ ] **No uppercase styling.** `grep -rn 'text-transform' --include='*.css' .` prints nothing; JSX strings for labels are lowercase (`grep -rnE ">[A-Z]{3,}<|label=\"[A-Z]{3,}\"" --include='*.tsx' .` prints nothing except units/meaningful case).
- [ ] **Fonts bundled.** `ls assets/fonts/` lists `Mluvka-variable.woff2`, `AzeretMono-variable.woff2` and `OFL.txt`; no `http` in CSS.
- [ ] **index.css loads first** in `main.tsx`.
- [ ] **Icons are ours.** No icon library import; no unicode arrows/symbols used as icons in JSX.
- [ ] **No knobs unless asked.** `grep -rn "Knob" --include='*.tsx' . | grep -v 'components/Knob.tsx'` prints nothing — or the user asked for knobs by name (say where).
- [ ] **Every control has a hint.** Each `BarSlider`/`NumberBox` has `hint=`, each `Segment` option / `List` item / `CellRow` cell / `Patch` node / `Toggle` carries a `hint`; custom controls spread `useHint(...)`; exactly one `Footer` (or `HintSlot`).
- [ ] **One flex at most**, and the one the user chose: count `GlassLens`, `LineScope`, photo `<img>` in a `Window`.
- [ ] **Glass is computed, not faked:** if there is glass, it is `GlassLens` (no CSS sheen anywhere).
- [ ] **Canvas size matches native.** `CANVAS_W/H` = `--panel-w/h` = the editor's base size.

## B. Screenshot checks (look at the PNGs, next to `reference-mockup.png`)

**Ground, lines, colour**
- [ ] Pure black ground; every box, rule and frame line is a crisp 1px bone line; the outer frame is drawn.
- [ ] Bone for words and lines, dim only for hint sentences, units, secondary words.
- [ ] The product colour appears only on: the hovered/dragged/selected thing, latched-on buttons, lit cells, live signal (wires, scope line, meter top), the one big readout, the one hero bar.
- [ ] Chosen tabs / segments / pressed buttons are bone fills with black words and a slanted bottom-right corner.
- [ ] No second hue anywhere except the reserved record red / sync green where they mean that.

**Frame**
- [ ] Header: mark top-left, lowercase bold name, then nothing until the preset box ▾ and ≡ on the right. No codes, versions, mode buttons.
- [ ] Footer: one hint line across the bottom.
- [ ] Tabs (if any) are separate boxes under the header.

**Type**
- [ ] Words are Mluvka, lowercase; numbers and units are Azeret with a space before the unit.
- [ ] Nothing below 9px; nothing clipped, overlapping or ellipsised except long names.

**Layout**
- [ ] One column of sections, each `label ─────`, content inset 10px; nothing crowded, no dead area > ~25%.
- [ ] The window is the smallest that fits (or an existing plugin's own size).

**Controls**
- [ ] Amounts are outlined bars with a bone fill and an Azeret value; exact values are number boxes.
- [ ] A signal path, if the plugin has one worth showing, is a Patch with curved wires and outlet tabs.
- [ ] Pictures sit in Windows with bone title strips.

**Hints** (the hint screenshot)
- [ ] The footer shows `name · value  sentence` for the hovered control; the sentence says what it does to the sound.

**Flex** (only if the user chose one)
- [ ] Glass: a capsule that visibly bends the picture at its rim, clear in the middle, colour fringe only at the rim, a bright edge top-left. Or photo window / line visualizer as specified.

## C. Behaviour spot-checks (in the running UI)

- [ ] Hover anything: its own lines and words switch to the product colour **instantly**; nothing fades, slides or outlines.
- [ ] Drag a bar: press jumps, Shift fine, double-click resets, value updates live, the hint stays up with the value.
- [ ] Drag a number box up/down; wheel over a stepped control: one notch = one step.
- [ ] Automate a parameter from the host (or mock bridge): the control follows.
- [ ] Play audio: wires brighten, scope and meter move — nothing else moves.
- [ ] Drag the glass lens (if any): it refracts what is under it and keeps up.
- [ ] Resize the editor: the panel scales as one piece, text stays sharp.
- [ ] Open the editor: no white flash. Hide it: meters, wires, scope and lens stop drawing.

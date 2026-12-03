# Tool / app UI checklist — GSDF Style Guide by Daftsins

Run this on **your own screenshot** before showing the user anything. Put it next to
`assets/app/reference-mockup.png` and look at both. Every line is PASS or FAIL. Fix every FAIL,
take a new screenshot and run the list again. Report the result in one line, e.g.
"checklist-app: 24/24 pass". The source checks of `checklist-plugin.md` §A apply to web and
Electron tools too (run them from `src/`); for the Moss editor (Lua), check the same things in the
Lua: colours only from the `style` table, no tweens, Mluvka + Azeret only.

## Frame
- [ ] Opaque pure black window. Nothing translucent, blurred or vibrant.
- [ ] One 1px bone frame; panes meet with single bone lines — no gaps, no floating cards, no radii.
- [ ] Menu bar (28px): mark, bold lowercase name, menu words; context dim on the right; at most one filled action.
- [ ] Every pane has a bone title strip with a lowercase title and an Azeret status on the right.
- [ ] The status bar is the hint line: `name · value  sentence` while hovering.

## Colour
- [ ] Black and bone lead; the product colour appears only on the hovered / selected / dragged / live thing, the primary action, the hero bar, selection gizmos.
- [ ] Chosen tabs and segments are bone fills with a slanted corner; no second hue except record red / sync green where they mean that.
- [ ] The product colour passes `check-colour.mjs`.

## Type
- [ ] Words Mluvka lowercase at 10.5px; numbers Azeret 9.5px with a space before units; nothing smaller.
- [ ] Values carry units; hints give an everyday example where a number is physical (2 m/s ≈ a brisk walk).

## Controls
- [ ] Lists turn the product colour on hover/selection — no wash, no box.
- [ ] Amounts are outlined bars; exact values and vectors are number boxes (x / y / z prefixes).
- [ ] Graphs (cards, chains, states) are Patches: boxes with outlet tabs, curved wires.
- [ ] Icons (if any) are the pixel line glyphs, 10 or 20px.

## Motion
- [ ] Hover and press are instant. Panels open instantly. Only signal / the viewport / the flex move.

## Side by side
- [ ] Next to `reference-mockup.png` the two look like one product family: the same lines, strips, density and use of colour. If yours looks heavier, rounder, greyer or more colourful, find the token you departed from and return to it.

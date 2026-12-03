---
name: gsdf-style
description: The GSDF Style Guide by Daftsins — the one house look for everything Daftsins make (audio plugins, the Moss engine and its editor, desktop and web tools) whenever a project names no other style. A Max/MSP-style patch sheet on pure black — bone 1px lines, nodes and wires, lowercase Mluvka words, Azeret Mono numbers, one colour per product, bars and number boxes instead of knobs, a quiet frame with a hint line, chrome that never animates, and one "flex" piece per product (liquid glass, a photo window or a line visualizer). Use whenever designing, mocking up, building, restyling or reviewing any UI in a GSDF project, when `gsdf cfg ui_style` is `gsdf`, or when the user asks for "the GSDF style", "the house style", "the patch look" or "the Daftsins style".
---

# GSDF Style Guide by Daftsins

One look for everything Daftsins (the person: composer, film sound, field recording) make, and for the Moss engine. **The files in `assets/` are
the spec — copy them, don't reinterpret them.** The prose explains how to use the code; where the
two disagree, the code wins. The human-facing brand book (for graphics made by hand) lives with the
brand files, not here.

## The look in one breath

A Max/MSP patch, inverted: **pure black, bone 1px lines**, boxes joined by curved wires, small
**lowercase** words. Black and bone always lead; **each product owns one colour** and uses it only
for what is live — hover, selected, dragging, signal. Words are **Mluvka**, numbers are
**Azeret Mono** (both Czech, both OFL). Values are **bars and number boxes**, not knobs. Every
product wears the same **quiet frame**: mark, name, preset, menu on top; one **hint line** at the
bottom. **The chrome never animates** — only signal moves. Each product gets **one flex piece**
that gives it personality: liquid glass, a photo window, or a line visualizer. Sharp corners, no
gradients, no shadows, no glow. The mood: the 80s imagined the future, but hyper clean.

## Pick the half

| Building | Read | Target picture | Before showing the user |
|---|---|---|---|
| An audio plugin GUI (VST3/AU/CLAP, JUCE + WebView) | `plugin.md` | `assets/plugin/reference-mockup.png` | `checklist-plugin.md` |
| A tool or app: the Moss editor, Electron, desktop, a web tool | `app.md` | `assets/app/reference-mockup.png` | `checklist-app.md` |

Both halves use **one component set** (`assets/plugin/components/`) and **one set of rules**; the
app half only changes density (`assets/app/tokens.css`: 10.5px type, 18px rows) and adds the
pane shell. Look at the target picture first, then read the guide, then copy the files it names.
A project that names its own style (PROJECT.md, a `UI-STYLE-GUIDE.md`, the user) overrides this
skill entirely — don't blend the two.

## The rules both halves share

1. **Black and bone.** Ground `#000000`, flat, no texture. Every structural line is 1px bone
   `#E8E4DA`. Fills are rare and mean something (an active tab, a value bar, a window strip).
2. **One product colour**, freely chosen, must pass `node assets/check-colour.mjs <hex>`. Never two
   in one view. Reserved for everyone: record/clip `#FF453A`, sync/ok `#5BD68C`.
3. **Hover, selection, drag = a colour change.** The control's own border, fill and words turn the
   product colour. No outlines with offsets, no washes, no glows, no transitions.
4. **Type:** lowercase Mluvka for words (product name 700); Azeret Mono for numbers, units, codes,
   readouts. Units after a space: `120 ms`, `-4.8 dB`, `2026-12-01`. No other fonts, no CDN.
5. **Patch vocabulary:** sections are `label ────────`; pictures go in a **Window** (1px box, bone
   title strip); signal paths are a **Patch** (nodes with an outlet tab, curved wires); an active
   tab or chosen segment is a bone fill with a **slanted bottom-right corner**.
6. **Values:** BarSlider for amounts, NumberBox for exact values. A knob only when the user asks.
7. **Quiet frame:** header = mark · lowercase name · preset ▾ · menu. Nothing else up there:
   modes and surfaces are tabs. Footer = the hint line: every control says what it does.
8. **Motion:** none in the chrome. Wires brighten with the level, scopes and meters draw, the flex
   piece reacts — that is all.
9. **One flex per product**, chosen with the user (ask, never add unasked):
   - **liquid glass** — `GlassLens.tsx` + `glass-core.ts`: a capsule lens that refracts a picture
     (per pixel, Apple-style). The only rounded, glossy thing allowed. Never fake it with CSS.
   - **photo window** — a Window holding a photo (field recording, location; colour allowed).
   - **line visualizer** — `LineScope.tsx`: scope / spectrum in hairlines and the product colour.
10. **Small, not cramped.** The smallest window that fits; when things don't fit, add a tab before
    shrinking type. Sharp corners everywhere (glass excepted). No gradients, no shadows, no blur.

## Making a widget the kit doesn't have

Anything new must look like it was always there. Build it from these and nothing else:

1. **Box:** 1px bone outline, square corners, black inside. Height `--ctl-h` for a control,
   `--row-ctl` for a row, `--node-h` for a patch node.
2. **Words:** lowercase Mluvka `--text-md`, bone. **Numbers:** Azeret `--text-sm`, unit after a space.
3. **Fill** only to show an amount (bone) or a chosen/active state (bone + slanted corner), or
   "live / on" (product colour + black text).
4. **States:** hover / drag / selected → its border, fill and words switch to `--ink-live`.
   Disabled → `--ink-rule`, words struck through if it is a choice. All instant.
5. **Pictures** (a curve, an envelope, a map, an XY pad) live in a **Window**; draw grids in
   `--ink-line` and the data in the product colour, 1–1.2px lines, no fills under curves.
6. **Hint:** spread `useHint({ title, value, text })` on it — one lowercase sentence about what it
   does to the sound (or the game).
7. **Tokens only.** A raw hex outside `tokens.css` is a bug; so is `opacity` on text.

If it still looks foreign, it is using something the kit doesn't (a radius, a shadow, a second
colour, a font, an animation). Remove that thing.

## Mockups

**The owner's final mockups are the look to match** (`assets/mockups/`, each an HTML file and its
render). Open them and put the build beside them at every look check; the written rules describe
them, they don't replace them:
- `plugin-final.html` / `.png`: panel **A · signal only** is the chosen plugin (hover is a colour
  change, nothing moves but signal). Panel B is the rejected variant.
- `moss-editor.html` / `.png`: the Moss editor in the same system, roomy (12 px, 24 px rows) and
  dense (10.5 px, 18 px rows). Black menu bar, bone strips, 7 px row squares, words over icons.
- `frames.html` / `.png`: the quiet frame (option 1) is the pick.

A mockup phase delivers 2–3 **real variants** (layout, density, which flex, where it sits), each a
self-contained HTML file in `.planning/design/`, built from this skill's assets so the chosen one
carries straight into the build. A recolour is not a variant.

## Done means

You screenshotted your own UI at the shipped size (once plain, once with a hint showing), ran the
matching checklist against it, fixed every failure, and only then showed the user — already
rebuilt (`gsdf rebuild`).

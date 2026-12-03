# GSDF Style Guide by Daftsins — tools and apps

The look for anything that is not a plugin: the **Moss editor**, Electron and desktop apps, web
tools, launchers, utilities. It is **the plugin style at tool density** — the same colours, fonts,
rules and components, with smaller type and tighter rows because a tool holds far more. Read
`plugin.md` §3–§11 first: everything there applies here. This page only adds what a tool needs.
Target: `assets/app/reference-mockup.png` (a slice of the Moss editor).

## 1. Identity

An ImGui-style window, drawn like a Max patch: panes split by 1px bone lines, each pane with a bone
title strip, everything else bone lines and lowercase words on pure black. Moss orange (`#E8892B`)
is the product colour in the Moss editor; another tool picks its own (`check-colour.mjs`). The
status bar is the hint line. Nothing translucent, nothing rounded, nothing animated but signal.

## 2. Files to copy, and where (web / Electron)

| From `assets/` | To `src/` | Notes |
|---|---|---|
| `app/tokens.css` | `index.css` | the same tokens at tool density; change only `--color-product` |
| `plugin/base.css` | top of `App.css` | shared base |
| `app/components/AppShell.tsx` + `shell.css` | `components/app/` | the frame: `AppShell`, `MenuBar`, `Pane` |
| `plugin/components/*`, `plugin/icons/*` | `components/`, `icons/` | THE control set — the same files a plugin uses |
| `app/fonts/*` | `assets/fonts/` | Mluvka + Azeret Mono, OFL |
| `app/electron-window.ts` | main process | opaque black window, traffic lights in the 28px menu bar |
| `app/glass.css` | with `GlassLens` | placement only; read it — the old translucent look is gone |

Fix the import paths when you copy (`AppShell.tsx` imports `../../plugin/components/Hint` and `Header.css`).

## 3. The frame

```
┌[mark] name  file edit view help ················ context  [play] ≡┐  MenuBar, 28px
├ pane ─────── n ┬───────── main view ─────────┬ inspector ─── kind ┤  Pane strips: bone, 18px
│ list / tree    │ Window body (canvas, 3D)    │ sections, bars,     │
├ bottom ────────┴─────────────────────────────┤ number boxes        │
│ Patch / console / timeline                   │                     │
├──────────────────────────────────────────────┴─────────────────────┤
│ name · value  hint sentence                              status   │  status bar = hint line
└────────────────────────────────────────────────────────────────────┘
```

- **MenuBar:** the mark, the bold lowercase name, menu words, then (right) context in dim and at
  most one or two actions. The primary action (Moss: play) may be `.btn.on` (product colour).
- **Panes** meet with one bone line; no gaps, no cards floating on a desk. Pane widths are tokens
  (`--pane-left`, `--pane-right`, `--pane-low`). A pane's strip carries its title and a status
  number (Azeret): `scene 31`, `wanderer creature`, `viewport 60 fps`.
- **Inside panes**, use the plugin components: `List` for trees and assets, `.sec` sections,
  `BarSlider` for amounts, `NumberBox` for exact values (`prefix="x"` for vectors), `Segment` for
  choices, `TabBar` for workspaces, `Patch` for graphs (Tell cards, signal chains, state machines),
  `Window` for pictures, `Modal` for confirmations.
- **Values show units with an everyday example in the hint**: `2.1 m/s` — "how fast it moves
  (2 m/s ≈ a brisk walk)".

## 4. Density

`app/tokens.css`: words 10.5px, numbers 9.5px, 18px rows, 16px controls, 18px pane strips,
6px pane padding. Never smaller. When a pane is crowded, add a tab or a collapsible section —
don't shrink type.

## 5. The Moss editor (LÖVE / Lua, not React)

**Icons in Moss are smooth line icons, not pixel glyphs** (owner, 2026-12-02: "the icons should
not be pixelated but smooth"). They are the editor mockup's 16-unit SVG paths (1.5 strokes,
square caps), baked big into `lib/ui/icons.png` by `moss-dev/tools/bake_ui_icons.py` and shrunk
smoothly at any ui scale. Use words where a word is enough; the menu bar is words, no icon boxes.

Moss draws its own UI. Use the **same tokens**, translated:

```lua
-- house style tokens for Lua (0..1 floats). Mirror app/tokens.css; change only `product`.
local style = {
  bg = {0, 0, 0}, bone = {0.910, 0.894, 0.855},              -- #000000, #E8E4DA
  dim = {0.545, 0.537, 0.514}, rule = {0.365, 0.357, 0.341},  -- #8B8983, #5D5B57
  line = {0.220, 0.216, 0.204},                               -- #383734
  product = {0.910, 0.537, 0.169},                            -- #E8892B (Moss orange)
  rec = {1.0, 0.271, 0.227}, sync = {0.357, 0.839, 0.549},    -- #FF453A, #5BD68C
  word = 10.5, num = 9.5, row = 18, ctl = 16, strip = 18, menubar = 28, pad = 6,
}
```

- Fonts: load Mluvka for words and Azeret Mono for numbers (desktop TTFs are in the brand kit:
  `moss-planning/brand/house-style/kit/fonts/`). If the runtime only reads a variable font at its
  default instance, make static 450/700 Mluvka and 300/400 Azeret instances (fonttools `instancer`)
  and ship those.
- Draw lines at whole pixels + 0.5 so 1px stays 1px; no anti-aliased fuzz on boxes.
- Hover / selection = switch the element's colour to `style.product`. Instant. No tweens.
- The viewport is the game's own render inside a pane; the editor chrome stays black and bone
  around it. Gizmos and selection boxes use the product colour.
- Tell cards are drawn as a **Patch**: card = node (1px box, title strip, outlet tab), the flow
  between cards = wires.

## 6. Electron specifics

`electron-window.ts`: opaque `#000000`, no vibrancy or acrylic, `hiddenInset` title bar with the
traffic lights in the menu bar (set `data-platform="darwin"` on `<html>` so `shell.css` leaves
78px for them). Show on `ready-to-show` so nothing flashes.

## 7. The web

A website is a separate design job (not yet decided) — when it starts, it begins from this
guide's tokens, fonts, patch vocabulary and flex rules, and the decisions get added here. Until
then, a web **tool** (a dashboard, an internal page) is just this app half in a browser.

## 8. Starting a new tool

1. Copy the files in §2; import `index.css` first.
2. Ask for the product colour (`check-colour.mjs`) and whether the tool has a flex (`plugin.md` §9).
3. Lay out panes: what is the main view, what is the list, what is the inspector, what goes at the bottom.
4. Compose `AppShell` + `MenuBar` + `Pane`s from the plugin components only. Write a hint for
   every control (status bar).
5. Screenshot it (headless Chrome for web, a real window capture for Electron, the Moss
   screenshot tool for Moss), put it next to `assets/app/reference-mockup.png`, run
   `checklist-app.md`, fix every fail, then show the user.

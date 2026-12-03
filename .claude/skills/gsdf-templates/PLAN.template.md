---
phase: "{{PHASE}}"
plan: "{{PLAN}}"
depends_on: []
requirements: [REQ-03]
estimated_tokens: 60000
drives: []
---
# Plan {{PHASE}}-{{PLAN}}: <title>

## Goal
One paragraph: what exists after this that didn't before.

## Context
Only what the executor needs, ≤ 30 lines. Point to files, don't quote them. The executor sees
no CLAUDE.md: copy here every project rule that binds these tasks. Name what is reused.

## Tasks

<task id="1">
  <name>Gain stage with a −60 to +12 dB range</name>
  <files>src/gain.cpp, tests/gain_test.cpp</files>
  <action>Exact steps, names and values. Every constant cites its source. What NOT to do, and why.</action>
  <verify kind="shell">cmake --build build && ctest --test-dir build -R Gain</verify>
  <fails_when>build error, or any ctest line reports Failed, or exit code != 0</fails_when>
  <done>The gain test passes at 44.1, 48 and 96 kHz and three input levels</done>
</task>

<task id="2">
  <name>Gain control in the editor</name>
  <files>ui/panel.json</files>
  <action>…</action>
  <verify kind="agent">Open the panel in the app, drag gain to both ends, screenshot: the readout shows −60 and +12</verify>
  <fails_when>the readout stops short of either end, or the control is missing</fails_when>
  <done>Screenshot shows the full range</done>
</task>

## Must-haves
- [ ] One bullet per observable outcome.

## Try it
What the user does once GSDF has rebuilt and installed it: where to find it, what to touch,
what should happen. Never a build command.

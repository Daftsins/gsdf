---
phase: "{{PHASE}}"
plan: "{{PLAN}}"
depends_on: []
requirements: [REQ-03]
---
# Plan {{PHASE}}-{{PLAN}}: <title>

## Goal
One paragraph: what exists after this that didn't before.

## Context
Only what the builder needs: the files to read, what to reuse, the project rules that bind these
tasks (the builder sees no CLAUDE.md). In a plugin project: the SDK pieces to use, looked up with
the `gsdf-sdk` skill.

## Tasks

<task name="Gain stage with a −60 to +12 dB range">
<files>src/gain.cpp, tests/gain_test.cpp</files>
<action>Exact steps, names and values. Every constant cites its source. What not to do, and why.</action>
<verify>ctest --test-dir build -R Gain</verify>
<done>The gain test passes at 44.1, 48 and 96 kHz</done>
</task>

<task name="Gain control in the editor">
<files>ui/panel.json</files>
<action>…</action>
<verify kind="agent">Open the panel, drag gain to both ends, screenshot: the readout shows −60 and +12</verify>
</task>

## Try it
What the user does once GSDF has rebuilt and installed it. Never a build command.

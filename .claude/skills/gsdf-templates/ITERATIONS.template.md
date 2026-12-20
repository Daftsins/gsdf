---
phase: "{{PHASE}}"
status: open
started: {{TIMESTAMP}}
approved: 
---
# Iterations — Phase {{PHASE}}

Written by `gsdf iter log`, one line each; `gsdf phase advance` sets `status: approved`.

- 14:05 — knob too small at 100% zoom → min size 44px, scales with the window [ui/knob.css]
- 14:40 — clicks when automating gain → smoothed every per-block parameter [src/params.cpp] | cause: parameters jumped once per block with no ramp; drive and mix had the same jump

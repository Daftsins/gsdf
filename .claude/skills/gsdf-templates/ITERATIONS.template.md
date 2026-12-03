---
phase: "{{PHASE}}"
status: open
started: {{TIMESTAMP}}
approved: 
---
# Iterations — Phase {{PHASE}}

Written by `gsdf iter log` and `gsdf fix done`, one line each; `gsdf phase advance` sets
`status: approved`. Don't edit by hand.

- 14:05 — knob too small at 100% zoom → min size 44px, scales with the window [ui/knob.css]
- 14:40 — FIX: clicks when automating gain | cause: gain jumped per block, no smoothing | family: every parameter read per block checked; drive and mix had the same jump | check: ctest -R Zipper [src/params.cpp]

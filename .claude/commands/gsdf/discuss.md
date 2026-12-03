---
description: Lock phase decisions through a few questions with recommended answers
argument-hint: "[N ...]"
allowed-tools: [Bash, Read, Write, Glob, Grep, WebSearch, WebFetch, AskUserQuestion]
---

Phase: `$ARGUMENTS` (default: current)

Settle what only the user can settle before the planner has to guess. Optional, inline, no
subagent. Several phase numbers: do each in order. None and several unplanned phases: one
multi-select question, "Which phases do you want a say in? The rest I'll decide."

**1. Brief.** `gsdf context N`. If the phase already has a CONTEXT file, ask: add to it,
replace it, or skip.

**2. Research first.** Read the code the phase touches, the project's docs, and the web where
the answer depends on facts. Then find 2–4 open questions specific to this phase: ranges and
defaults, what an interaction does, what happens at the extremes, empty and error states.
Don't ask what Claude should decide: implementation, architecture, which library.

**3. One question at a time**, 2–4 concrete options with values ("−60 to +12 dB, default 0"),
the first marked *(Recommended)* with one line on why, in the user's terms. Say they can type
their own answer. With `plain_language` on, ask about what they see, hear and do. In a plugin
project, talk in sound and signal flow. Eight questions per phase at most.

A `ui` phase also settles, unless PROJECT.md already does: the product colour (the `gsdf-style`
guide is the default look; offer 3–4 colours that suit the product) and the one flex piece
(liquid glass, a photo window or a line visualizer, or none).

**Scope is fixed.** A new capability is its own phase: `gsdf defer "<it>"`, don't absorb it.

**4. Write `N-CONTEXT.md`** in `gsdf phase dir N`, shaped like `CONTEXT.template.md`: decisions
with values, rejected options with reasons, questions left to the planner. A rule that outlives
the phase also goes to `gsdf note "DECISION: <it>"`.

Then: "Next: `/gsdf:plan N`."

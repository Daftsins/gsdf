---
description: Turn a phase into plans (asks first only what only the user can decide)
argument-hint: "[N] [--auto] [--research]"
allowed-tools: [Bash, Read, Write, Glob, Grep, Agent, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

**1. Start.** N defaults to the phase `gsdf next` names. If `gsdf plans N` already lists plans and
the user didn't ask to re-plan, say so and stop. If N is the phase `gsdf next` names:
`gsdf phase start N plan`.

**2. Ask only what only the user can decide** — how it should look, sound or feel, or what's in or
out — and only if the roadmap and the project don't already say. At most three questions, each with
2–4 options and a recommended first option with a one-line reason. Skip this with `--auto` or when
`gsdf cfg auto` is on and the answer is clear enough to pick yourself. Record each answer with
`gsdf note "<phase N: the decision>"`.

**3. Plan.** Spawn one `gsdf-planner` in mode `phase` with, verbatim: the output of `gsdf context N`,
the absolute path from `gsdf phase dir N`, the user's answers, and `--research` if given. Then
`gsdf lint N`; a failure goes back to the planner once with lint's text.

**4. Report** the planner's three lines. Without `--auto`, ask once: build now (recommended), adjust,
or stop. With `--auto`: "Next: `/gsdf:execute N`."

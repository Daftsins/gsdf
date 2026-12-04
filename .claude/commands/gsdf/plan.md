---
description: Decompose a phase into executable plans
argument-hint: "[N] [--auto] [--research|--skip-research]"
allowed-tools: [Bash, Read, Write, Glob, Grep, Agent, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

**0. Confirm.** N defaults to the phase `gsdf next` names. If `gsdf plans N` already lists plans
and the user didn't ask to re-plan, say so and stop. A **blocked** phase is the exception:
re-planning is its fix.

If N is the phase `gsdf next` names, run `gsdf phase start N plan`. Planning ahead for a later
phase doesn't move the pointer, so skip it then.

**1. Spawn one `gsdf-planner`** in mode `phase` with, verbatim: the output of `gsdf context N`,
the absolute path from `gsdf phase dir N`, and `--research` / `--skip-research` if given. For a
blocked phase, add the blocked plan's SUMMARY path: the planner writes replacement plans with
new numbers and marks the old one replaced with `gsdf plans N --supersede <plan> --why "<reason>"`.
Add nothing else.

**2. Check.** `gsdf lint N` and `gsdf conflicts N`. A non-zero exit names the plan and the
problem: pass that text back to the planner once. Wrong again: show the problem and stop.
Don't fix plans yourself.

**3. Report.** `Phase N: <n> plans, waves <gsdf waves N>`, then the planner's five lines.
Without `--auto`, one question: execute now (recommended), adjust, or stop. With `--auto`:
"Next: `/gsdf:execute N`."

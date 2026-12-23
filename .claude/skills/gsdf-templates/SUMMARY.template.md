---
phase: "{{PHASE}}"
plan: "{{PLAN}}"
status: complete
---
# Summary {{PHASE}}-{{PLAN}}

`status:` is complete, partial, blocked or superseded (a decision replaced this plan before it was
built: say which decision and which plan replaces it; its checks no longer run).

## Delivered
What now exists, one line of evidence each (the command and the line that decided it).

## Try it
Copied from the plan, corrected to what really exists. Never a build command.

## Needs human check
What no command can settle: how it looks, feels, sounds.

## Deviations
"None", or what differed from the plan and why; the cause of any bug hit.

## Deferred
Out-of-scope problems found.

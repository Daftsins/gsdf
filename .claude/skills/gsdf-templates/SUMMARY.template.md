---
phase: "{{PHASE}}"
plan: "{{PLAN}}"
status: complete
---
# Summary {{PHASE}}-{{PLAN}}

`status:` is one of complete | partial | blocked | superseded.

## Delivered
The Must-haves, each ✅/❌ with one line of evidence.

## Verification
Evidence, not adjectives: the exit code and the line judged against `<fails_when>`.

| Task | Check | Before (gsdf red) | After | The line that decided it |
|---|---|---|---|---|
| 1 | ctest -R Gain | exit 8 | exit 0 | `12/12 tests passed` |

## Try it
Copied from the plan, corrected to what really exists. Never a build command.

## Needs human check
What no command can settle: how it looks, feels, sounds. One bullet each.

## Deviations
"None", or bullets: what differed from the plan, checks strengthened, causes of bugs hit.

## Deferred
Out-of-scope problems found. The orchestrator records them with `gsdf defer`.

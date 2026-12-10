---
description: Run a phase's plans in waves, then enter iterate mode
argument-hint: "[N]"
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, Agent, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

**0. Confirm.** `gsdf next` must say `execute N`, unless the user named the phase. Otherwise
say what state the phase is in and stop: this command spawns agents that write code.

**1. Gate.**

```bash
gsdf phase start N execute
gsdf lint N          # exit 1 names the plan and the problem
gsdf conflicts N     # exit 1: two plans in one wave write the same file or drive the same app
```

Either failing means the plans aren't executable: show the output and say
"`/gsdf:plan N` fixes the plans." Don't fix plans yourself.

**2. Waves.** `gsdf waves N` gives the order; `gsdf plans N` gives each plan's status. Skip
plans whose status is `complete` or `superseded`. Per wave, spawn one `gsdf-executor` per plan,
all in one message, each with only the absolute path of its PLAN.md. Set the Agent `model` to
`gsdf cfg executor_model` (omit it for `inherit`). Wait for the whole wave before the next.

Each executor returns its status, its `## Delivered` block and any deferred items. Don't read
SUMMARY files into this session; `gsdf tryit` exists for that. Record each deferred item with
`gsdf defer "<it>"`.

**3. A plan comes back `blocked` or `partial`:** run it once more with `model: opus`, passing the
plan path and its summary path. Still not `complete`: stop before the next wave, show the plan,
task and check output, and say "`/gsdf:plan N` re-plans it."

**4. After the last wave.**

```bash
gsdf verify N
```

`gsdf verify N` runs the steps for what the phase touched; a step stopped at its limit is a FAIL
to fix like any other. Exit 0: go on. Exit 1: read the FAIL lines, fix the cause in place yourself, following
`gsdf rules`, and run it again; don't spawn other agents to fix. Exit 3: perform each `AGENT`
step (editor or MCP check, or ask the user to listen or look), record it with
`gsdf verify-record <key> pass|fail "<what you saw>" --phase N`, and run verify again. Exit 2:
nothing is configured; say so plainly, the phase is unproven.

```bash
gsdf rebuild                    # builds AND installs; a failure is yours to fix first
gsdf phase start N iterate
gsdf tryit N
```

**5. Open what there is to look at.** A mockup phase: open each mockup in the browser, named
A, B, C. A UI phase with a dev server: start it in the background and open it.

**6. Enter iterate mode.** Print the `tryit` output, then one line: "Iterate mode. Tell me what
to change. Say **approved** when it's right." From here follow `/gsdf:iterate`.

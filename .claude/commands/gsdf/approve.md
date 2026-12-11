---
description: Approve the phase — verify, review, one commit, advance
argument-hint: "[N]"
allowed-tools: [Bash, Read, Write, Edit, Glob, Grep, Skill, AskUserQuestion]
---

Phase: `$ARGUMENTS` (default: current)

**0. Confirm.** `gsdf next` must say `iterate N` (or the user named N). Otherwise say what state
the phase is in and stop: this command commits. Then `gsdf phase start N approve`.
In a plugin project, if `gsdf tune values` shows moved values not yet baked, ask whether to bake
them (`/gsdf:tune N`, `gsdf tune bake N`) or drop them before verifying.

**1. Verify.** `gsdf verify N --plans` runs every plan's shell checks and only the steps for the areas
the phase touched. It lists each skipped step with its reason; a step that ran and failed blocks.
A step over its time limit is stopped and counts as failed. The full suite is not run here. A step or check that passed on this same tree (execute's verify) is reported, not run again; `--fresh` runs it.

- Exit 0: go on.
- Exit 1: "Not approved: <what failed>. Still in iterate mode." Run
  `gsdf phase start N iterate` and stop. Fixing it is the next iteration.
- Exit 3: perform each `AGENT` step (editor, MCP, or ask the user to look), record it
  with `gsdf verify-record <key> pass|fail "<what you saw>" --phase N`, run verify again.

Copy its summary line into the report; never write a pass you didn't see run.

**2. Review** (only if `gsdf cfg review` is on). The rules are `REVIEW.md` in the
`gsdf-templates` skill folder (`~/.claude/skills/gsdf-templates/` or
`.claude/skills/gsdf-templates/`). If the repo root has no `REVIEW.md`, copy GSDF's there for the
review and delete it straight after, so it never lands in the commit; if the project has its
own, use that. Then run the `code-review` skill at `low` on the uncommitted diff
(`/code-review low`).

Show the findings in plain words, each with a recommendation. The user decides which to fix.
Each fix goes through the fix gate as in `/gsdf:iterate` (`gsdf fix start` … `gsdf fix done`),
then run step 1 again. Nothing found is a fine answer.

**3. Advance.** `gsdf phase advance N` marks the phase complete and moves to the next one.

**4. Commit once.** Look first: `git status --porcelain`. Build output or dependencies in the
list (`build/`, `node_modules/`, `dist/`…) mean `.gitignore` is missing entries: stop and offer
to add them. More than ~60 files: show the list and get a yes.

Write the message in the user's voice: lowercase plain words, a comma-separated list of what
changed for a person, one line, no `type(scope):` prefix, no body, never a co-author, Claude,
AI or "generated with" line. Like:
- `box3d in, jolt and the old collision out, the mover is box3d's own now`
- `style guide gets product colours and one flex piece, masthead and status strip become header and footer`

```bash
gsdf commit-check "<msg>"     # fix the message until it passes
git add -A && git commit -m "<msg>"
```

**5. Report** in four lines: approved phase N with the commit hash; the verify summary line;
review findings fixed or left; the next phase and "`/gsdf:discuss <next>` or `/gsdf:plan <next>`".

With `gsdf cfg auto` on and not already inside `/gsdf:auto`: say "Building the rest on my own."
and run `/gsdf:auto`.

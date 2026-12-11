# GSDF 2.0 core model — the contract the CLI implements

Every rule here has one owner in `bin/gsdf`. Tolerant reading lives only in `gsdf migrate`;
everything else reads the strict format, and everything gsdf writes is read back through the
same parser before the command returns.

## 1. Layout (strict)

```
.planning/
  PROJECT.md  REQUIREMENTS.md (optional)  ROADMAP.md  STATE.md (human notes only)
  config.json         settings, verify steps, preset, protected files
  state.json          machine state, written only by gsdf: {"active": "<id>", "mode": "...", "since": "...", "full_suite": {...}}
  FULL-VERIFY.json    agent records of `gsdf verify --full`, each with the commit it was made at
  protected.lock      sha256 of protected files (never-loosen gate)
  phases/<id>-<slug>/ <id>-CONTEXT.md  <id>-RESEARCH.md  <id>-<pp>-PLAN.md  <id>-<pp>-SUMMARY.md
                      <id>-ITERATIONS.md  <id>-SKIPPED.md  <id>-RED.json  <id>-VERIFY.json
  quick/NNN-<slug>/
  milestones/<name>/  archived roadmap + phases (`gsdf milestone close`); never read by routing
  logs/               full verify/rebuild output (gitignored)
```

## 2. PhaseId (owner: `PhaseId`)

- Grammar: `^\d+(\.\d+)*$`. Anything else is an error, never a guess.
- Canonical spelling: first segment zero-padded to 2, other segments **verbatim**: `2.1`→`02.1`,
  `20.10` stays, `20.2.1` stays, `56.05` ≠ `56.5`.
- Identity = canonical spelling. Two ROADMAP entries or dirs with the same identity are a lint
  error naming both. Two that differ only by padding inside a later segment (`56.5`/`56.05`) are
  also an error ("ambiguous").
- **Order = position in ROADMAP.md.** Never numeric. Dirs not in ROADMAP are an error ("orphan
  phase dir"), reported by `gsdf check`.
- `phase dir X` creates `<canonical>-<slug>` and must resolve it back to X before returning.

## 3. ROADMAP.md (strict)

Phase entries are headings `## Phase <id>: <name>` (any of `##`/`###`). The id may be spelled
freely (`Phase 1`, `Phase 01`): identity is canonical, so that is never ambiguous. Folders and
files gsdf creates are always canonical; a non-canonical folder is a migrate case. Everything under a
heading until the next phase heading is that phase's block (goal, requirements, success
criteria). ROADMAP defines **which phases exist and their order**, nothing else; completion is
never read from it (approve ticks a human-facing `Status: done` line for readers).

## 4. Phase state (owner: `phase_state`) — computed from the phase dir only

| state | condition (first match wins) |
|---|---|
| `skipped` | `<id>-SKIPPED.md` exists |
| `complete` | `<id>-ITERATIONS.md` has `status: approved` |
| `unplanned` | no PLAN files |
| `blocked` | any summary has status `blocked` or `partial` (and no newer superseding plan) |
| `executed` | every non-superseded plan has a `complete` summary |
| `executing` | some plan has a summary or `mode` is execute for this phase |
| `planned` | plans exist, no summaries |

Summary `status` ∈ {complete, partial, blocked, superseded}; anything else is a lint error.
A plan whose summary is `superseded` is ignored by state, waves, verify and lint.

## 5. Routing (owner: `route`) — `gsdf next`

```
no .planning or no ROADMAP phases     → new-project
A = state.json active
if A exists and phase_state(A) ∉ {complete, skipped}:  P = A
else P = first phase in ROADMAP order with state ∉ {complete, skipped}
none                                  → milestone-done
verb(P): unplanned→plan  planned|executing→execute  blocked→blocked  executed→iterate
P unplanned|planned with a `**Waits for**: <path> <id>` whose phase there is not
  complete|skipped                    → waiting (the reason names it); work under way never waits
```
`gsdf phase retire <id> "<reason>"` moves a phase dir to `phases/.retired/` (its phase left the
roadmap, or the id now means new work; never an approved phase). `gsdf plans <id> --supersede
<plan> --why "<reason>"` marks a plan as replaced: one that never ran, or a `blocked`/`partial` one
(its summary is kept, `was:` names the old status); a `complete` plan is never replaced.
No other heuristic. A PLAN file alone never makes a phase "started". Writing plans ahead for a
later phase does not move the pointer.

**Pointer writers:** `gsdf phase start <id> [plan|execute|iterate]` (called by /gsdf:plan,
/gsdf:execute, /gsdf:iterate, /gsdf:auto), `gsdf phase advance <id>` (approve: marks complete,
moves the pointer to the next open phase in ROADMAP order, mode idle), `gsdf phase skip <id>`.

## 6. PLAN.md (owner: `parse_plan`) — nothing else reads plan text

- Fenced code blocks and inline code spans are blanked first.
- Frontmatter: a YAML subset (scalars, `[a, b]`, block lists, one level of nesting).
  Keys used: `phase, plan, depends_on, files_modified, drives, requirements, estimated_tokens`.
- Tasks: `<task ...>` elements whose tag starts a line. A `<task` anywhere else is reported as
  "stray <task> at line N" (an error, not a task).
- Inside a task: `<files>` (comma/newline separated; an entry starting with `(` means none),
  `<verify kind="shell|agent">` (default shell), `<fails_when>`, `<done>`, `<action>`.
- `depends_on` entries are PlanRefs: `"03"` = this phase, `"13-03"` / `"20.2.1-04"` = other phase.
  Unknown refs are lint errors; a cross-phase ref to an unexecuted plan is a lint error.
- Shell verifies are syntax-checked with `bash -n` at lint time.

## 7. Verify (owner: `verify_steps`)

`config.verify` is an ordered map; every key is accounted for, in order:
- string or `{"run": "..."}` → shell, cwd = project root, stdin /dev/null, one time limit per step:
  `verify_timeout` (`gsdf cfg verify_timeout`; its default is measured from the slowest step). Over
  the limit the whole process group gets SIGTERM, then SIGKILL after 10 s, and the step FAILs as
  stopped. Output: `PASS <key> (Ns)` or `FAIL <key> (exit N)` + error lines + last 30 lines; full
  output in `logs/verify-<key>.log`.
- `{"agent": "<what to check>"}` → listed as an agent step; Claude performs it and records
  `gsdf verify-record <key> pass|fail "<note>"` (stored in `<id>-VERIFY.json`).
- `{"skip": "<reason>"}` → printed as `SKIP <key>: <reason>`.
- Two optional keys, set with `gsdf cfg verify.<step>.paths <path>...` and
  `gsdf cfg verify.<step>.milestone on|off`: `paths` (a folder ends in `/`; a file or glob otherwise)
  lists what the step covers; `milestone` (also for an agent step) makes it run only in the full suite.
- Selection: `gsdf verify N` runs a step unless `milestone` is on or no changed file (git diff to
  HEAD, plus new files) is under its `paths`. A step with no `paths` always runs. Each step not run
  is printed `SKIP <key>` and skipped with its reason; the last line counts ran and skipped.
  With no git history every step runs. Plan checks always run under `--plans`.
Exit: 0 all pass, 1 any fail, 3 agent steps unrecorded, 2 nothing configured.
`--plans` also runs every non-superseded plan's shell verifies.
A command that passed on the same tree (HEAD, the uncommitted diff and untracked files, `.planning/` aside;
`verify-passed.json`) is reported `PASS … (unchanged since …)` and not run again; `--fresh` runs everything, and
`--full` never reuses.
`gsdf verify --full` (no phase, no `--plans`) ignores `paths` and `milestone` and runs every step. It does
not replay plan checks: each proved its plan at approve, and later phases may change what it looked at. Its agent steps are recorded with `gsdf verify-record <key>
pass|fail "<note>" --full` in `FULL-VERIFY.json` and count only at the commit they were made at. A pass sets
`full_suite` in `state.json` (`gsdf state` shows it). `gsdf milestone close "<name>"` runs it first,
refuses on a failure (exit 1) or a pending agent step (exit 3), and only then moves ROADMAP.md and
the phases into `milestones/<name>/`.
Protected files changed without `gsdf protect accept` → FAIL.

## 8. Root-cause gates (D6)

- `gsdf red <id>-<pp>`: runs the plan's shell verifies BEFORE work; records exit codes in
  `<id>-RED.json`; any verify that already passes is printed as "passes before the work — it
  cannot prove this task". Approve lists plans without a red record.
- `gsdf fix start <id> "<symptom>" --check "<cmd>" [--files a,b]`: the check must FAIL now
  (else refuse: "this check does not reproduce the bug"). If ≥2 earlier fixes in the project
  touched any of the same files → exit 3 "third fix in this area: stop for a root-cause review
  with the user" unless `--reviewed "<what the review decided>"`.
- `gsdf fix done <id> --cause "<root cause>" --family "<where else this class could live, and what was checked>"`:
  the check must PASS now; logs a FIX entry in ITERATIONS with cause, family, check, files.
- `config.protected` = paths whose content may not change silently (thresholds, reference
  renders). `gsdf protect lock` hashes them; verify fails on drift until
  `gsdf protect accept "<user's reason>"` (only after the user agrees).

## 9. Commits (D10) — owner: `commit_check`, run by the commit hook

Allowed only when `state.json` mode is `approve` or `quick` (or no gsdf project). Message:
one line, starts lowercase, no `type(scope):` prefix, no "Co-Authored-By", no "Claude",
"Generated with", "AI", emoji. Author/committer = the user's git identity.

## 10. Bugs

`gsdf bug "<text>" [--class <phase-id|routing|plan-parse|verify|args|docs|other>]`. `gsdf bugs`
groups by class and shows "class X hit N times". Agents never hand-edit `.planning/` structure
to work around a gsdf bug.

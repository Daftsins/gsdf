#!/usr/bin/env bash
# tests/test_cli.sh — every gsdf subcommand against tests/fixtures/. No network, no build.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
GSDF="$ROOT/bin/gsdf"
FIX="$ROOT/tests/fixtures"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
PASS=0; FAIL=0

ok()   { PASS=$((PASS+1)); printf '  ok   %s\n' "$1"; }
bad()  { FAIL=$((FAIL+1)); printf '  FAIL %s\n       want: %s\n       got:  %s\n' "$1" "$2" "$3"; }
is()   { [ "$2" = "$3" ] && ok "$1" || bad "$1" "$3" "$2"; }          # is <name> <got> <want>
has()  { case "$2" in *"$3"*) ok "$1";; *) bad "$1" "contains: $3" "$(printf '%s' "$2" | head -3)";; esac; }
hasnt(){ case "$2" in *"$3"*) bad "$1" "must NOT contain: $3" "found it";; *) ok "$1";; esac; }
sandbox() { rm -rf "$WORK/s"; cp -R "$FIX/$1" "$WORK/s"; cd "$WORK/s"; }

echo "== 1. gsdf next covers every state (spec 5.3) =="
cd "$FIX/empty";                is "next: no .planning"      "$("$GSDF" next)" "new-project"
cd "$FIX/native-plan";          is "next: plan"              "$("$GSDF" next)" "plan 01"
cd "$FIX/native-execute";       is "next: execute"           "$("$GSDF" next)" "execute 01"
cd "$FIX/native-iterate";       is "next: iterate"           "$("$GSDF" next)" "iterate 01"
cd "$FIX/native-milestone-done";is "next: milestone-done"    "$("$GSDF" next)" "milestone-done"

echo "== 1b. degenerate trees never report a finished milestone =="
E="$WORK/degen"; rm -rf "$E"; mkdir -p "$E/.planning"; cd "$E"
is "empty .planning is not milestone-done" "$("$GSDF" next)" "new-project"
printf '# Roadmap\n\nProse with no parseable phase headings.\n' > .planning/ROADMAP.md
is "unparseable roadmap is not milestone-done" "$("$GSDF" next)" "new-project"
rm -rf "$E"; mkdir -p "$E/.planning/phases/01-thing"; cd "$E"
printf -- '---\nphase: 01\nplan: 01\n---\n# p\n' > .planning/phases/01-thing/01-01-PLAN.md
is "phases with no ROADMAP still work" "$("$GSDF" next)" "execute 01"
rm -rf "$E"; mkdir -p "$E/.planning/phases/02-alpha" "$E/.planning/phases/02-beta"; cd "$E"
has "duplicate phase number warns" "$("$GSDF" phase list 2>&1)" "claimed by both 02-alpha and 02-beta"
has "duplicate resolves deterministically" "$("$GSDF" phase list 2>/dev/null)" "| 02 | alpha |"

echo "== 1c. a blocked plan is not a finished one =="
sandbox native-execute
# give 01-02 a summary that reports blocked, as a stopped executor writes
printf -- '---\nphase: 01\nplan: 02\nstatus: blocked\ncommits: []\n---\n# Summary\n## Delivered\nnothing\n' \
  > .planning/phases/01-drive/01-02-SUMMARY.md
is "blocked phase is not iterate" "$("$GSDF" next)" "blocked 01"
has "phase list shows blocked" "$("$GSDF" phase list)" "| 01 | drive | blocked |"
has "phase current shows blocked" "$("$GSDF" phase current)" "blocked"
# a partial summary is equally not done
sed -i.bak 's/^status: blocked/status: partial/' .planning/phases/01-drive/01-02-SUMMARY.md && rm -f .planning/phases/01-drive/*.bak
is "partial phase is not iterate either" "$("$GSDF" next)" "blocked 01"
# and a clean summary still reaches iterate
sed -i.bak 's/^status: partial/status: complete/' .planning/phases/01-drive/01-02-SUMMARY.md && rm -f .planning/phases/01-drive/*.bak
is "complete summaries reach iterate" "$("$GSDF" next)" "iterate 01"

echo "== 2. spec 4a: pre-existing GSD projects =="
cd "$FIX/original-midphase"
is "original: next"             "$("$GSDF" next)"            "execute 02"
is "original: waves honor wave:" "$("$GSDF" waves 02)"       '[["01"], ["02"]]'
is "original: phase current"    "$("$GSDF" phase current)"   "02 gain-stage execute"
has "original: 01 complete via VERIFICATION" "$("$GSDF" phase list)" "| 01 | foundation | complete |"
has "original: context has codebase conventions" "$("$GSDF" context 02)" "Parameter IDs are lowercase snake_case"
has "original: tryit falls back to Accomplishments" "$("$GSDF" tryit 02)" "ParamIDs::gain"
cd "$FIX/core-midphase"
is "core: next"                 "$("$GSDF" next)"            "iterate 02"
is "core: 01 complete via UAT"  "$("$GSDF" phase current)"   "02 transport iterate"
has "core: context includes continue-here.md" "$("$GSDF" context 02)" "never went through UAT"
hasnt "core: DISCUSSION-LOG not read" "$("$GSDF" context 02)" "Gray area: crossfade shape"

echo "== 3. reads never write (spec 4a, 5) =="
for f in original-midphase core-midphase native-iterate; do
  sandbox "$f"; git init -q . && git add -A && git commit -qm base
  "$GSDF" next >/dev/null; "$GSDF" phase list >/dev/null; "$GSDF" phase current >/dev/null
  "$GSDF" plans 02 >/dev/null 2>&1; "$GSDF" waves 02 >/dev/null 2>&1
  "$GSDF" context 02 >/dev/null 2>&1; "$GSDF" tryit 02 >/dev/null 2>&1; "$GSDF" state >/dev/null
  is "reads are pure: $f" "$(git status --porcelain)" ""
done

echo "== 4. adopt is idempotent and never touches phases/ =="
for f in original-midphase core-midphase; do
  sandbox "$f"; "$GSDF" adopt >/dev/null
  cp -R .planning "$WORK/after1"; "$GSDF" adopt >/dev/null
  is "adopt idempotent: $f" "$(diff -r "$WORK/after1" .planning)" ""
  rm -rf "$WORK/after1"
done
sandbox original-midphase; git init -q . && git add -A && git commit -qm base
"$GSDF" adopt >/dev/null
is "adopt writes only config.json" "$(git status --porcelain)" " M .planning/config.json"
has "adopt detected nothing to invent" "$(cat .planning/config.json)" '"commit_docs": true'

echo "== 4b. adopt never destroys a config it cannot parse =="
sandbox original-midphase
printf '{ "model_profile": "quality", broken' > .planning/config.json
"$GSDF" adopt >/dev/null 2>&1; is "adopt refuses invalid config.json" "$?" "1"
has "and says why" "$("$GSDF" adopt 2>&1)" "refusing to overwrite it"
is "the file is untouched" "$(cat .planning/config.json)" '{ "model_profile": "quality", broken'
is "reads still tolerate it" "$("$GSDF" next)" "execute 02"
# malformed trees must never crash, only exit 0 or 1
sandbox original-midphase
printf -- '---\ndepends_on: [not-closed\nestimated_tokens: abc\n---\n' > .planning/phases/02-gain-stage/02-03-PLAN.md
for sub in "plans 2" "waves 2" "conflicts 2" "context 2" "tryit 2" "phase list" "next"; do
  "$GSDF" $sub >/dev/null 2>&1; rc=$?
  [ $rc -le 1 ] && ok "malformed plan: gsdf $sub exits $rc" || bad "gsdf $sub" "crashed rc=$rc"
done

echo "== 5. waves =="
cd "$FIX/native-execute";  is "waves: depends_on topo" "$("$GSDF" waves 01)" '[["01"], ["02"]]'
sandbox native-execute
printf -- '---\nphase: 01\nplan: 03\n---\n# Plan 01-03\n' > .planning/phases/01-drive/01-03-PLAN.md
is "waves: any plan lacking depends_on -> serial" "$("$GSDF" waves 01)" '[["01"], ["02"], ["03"]]'
sandbox native-iterate
sed -i.bak 's/^depends_on: \["01"\]/depends_on: []/' .planning/phases/01-drive/01-02-PLAN.md && rm -f .planning/phases/01-drive/*.bak
is "waves: independent plans run parallel" "$("$GSDF" waves 01)" '[["01", "02"]]'

echo "== 5b. same-wave file conflicts are detectable, not just asserted =="
cd "$FIX/native-execute"; is "no conflict in a serial phase" "$("$GSDF" conflicts 1)" "no same-wave file conflicts in phase 01"
sandbox native-execute
# make 01-02 parallel with 01-01 AND have it write a file 01-01 already writes
sed -i.bak 's/^depends_on: \["01"\]/depends_on: []/' .planning/phases/01-drive/01-02-PLAN.md
sed -i.bak 's|<files>Source/dsp/Shaper.h</files>|<files>Source/ParamIDs.h</files>|' .planning/phases/01-drive/01-02-PLAN.md
rm -f .planning/phases/01-drive/*.bak
is "same wave now" "$("$GSDF" waves 1)" '[["01", "02"]]'
"$GSDF" conflicts 1 >/dev/null 2>&1; is "conflict exits non-zero" "$?" "1"
has "conflict names the file" "$("$GSDF" conflicts 1)" "both write Source/ParamIDs.h"

echo "== 5b2. two same-wave plans driving one app conflict =="
sandbox native-execute
sed -i.bak 's/^depends_on: \["01"\]/depends_on: []/' .planning/phases/01-drive/01-02-PLAN.md
sed -i.bak 's/^phase: \(.*\)$/phase: \1\
drives: [moss]/' .planning/phases/01-drive/01-01-PLAN.md .planning/phases/01-drive/01-02-PLAN.md
rm -f .planning/phases/01-drive/*.bak
"$GSDF" conflicts 1 >/dev/null 2>&1; is "shared app exits non-zero" "$?" "1"
has "conflict names the app" "$("$GSDF" conflicts 1)" "both drive moss"

echo "== 5c. requirements are extracted as blocks, not lines =="
cd "$FIX/native-execute"
CTX="$("$GSDF" context 1)"
has "wrapped requirement keeps its continuation" "$CTX" "automatable parameter and displayed as a whole percentage"
has "second requirement complete too" "$CTX" "keeps its alias floor below -80 dBFS"
hasnt "out-of-scope bullet mentioning a REQ id is excluded" "$CTX" "not a loudness normaliser"
hasnt "unrelated requirement excluded" "$CTX" "REQ-04"

echo "== 5c3. requirement ids are not all spelled REQ- =="
# A project numbering by domain (ENG-01, LAYER-03) and writing checkbox bullets got NO
# requirements block at all, and nothing said so.
sandbox native-execute
python3 - <<'PY'
import pathlib
p = pathlib.Path(".planning/REQUIREMENTS.md")
p.write_text("""# Requirements: Widget

## v1 (must have)

### Audio Engine

- [ ] **ENG-01**: A drive parameter, range 0..100%, exposed to the host and displayed
  as a whole percentage.
- [ ] **ENG-02**: Antiderivative antialiasing keeps the alias floor below -80 dBFS.
- [x] **LAYER-03**: One knob and a level meter in the webview.

## Out of scope

- Oversampling. (The compensation in ENG-02 is not a loudness normaliser.)
""")
r = pathlib.Path(".planning/ROADMAP.md"); t = r.read_text()
t = t.replace("**Requirements**: REQ-01, REQ-02, REQ-03",
              "**Requirements**: ENG-01, ENG-02, ENG-99\n"
              "**Notes**: ids are UTF-8 text and the UI meets WCAG-2 contrast.")
r.write_text(t)
PY
CTX="$("$GSDF" context 1)"
has "domain-prefixed id is found"        "$CTX" "exposed to the host"
has "and its wrapped continuation"       "$CTX" "as a whole percentage"
has "second domain id too"               "$CTX" "alias floor below -80 dBFS"
hasnt "uncited requirement excluded"     "$CTX" "One knob and a level meter"
hasnt "out-of-scope mention is not a definition" "$CTX" "is not a loudness normaliser"
has "a dangling cited id is named"       "$CTX" "not defined in REQUIREMENTS.md: ENG-99"
hasnt "UTF-8 is not a requirement id"    "$CTX" "not defined in REQUIREMENTS.md: UTF-8"
hasnt "WCAG-2 is not one either"         "$CTX" "WCAG-2]"
# and a phase citing only undefined ids still says so rather than printing nothing
sandbox native-execute
sed -i.bak 's/^\*\*Requirements\*\*: REQ-01, REQ-02, REQ-03/**Requirements**: REQ-77/' .planning/ROADMAP.md
rm -f .planning/*.bak
has "all-dangling phase is not silent" "$("$GSDF" context 1)" "not defined in REQUIREMENTS.md: REQ-77"

echo "== 5c2. a zero-padded decimal heading is the same phase as its normalized number =="
# /gsdf:phase writes inserted phases padded ("### Phase 01.1:") while num normalizes to "1.1".
# Comparing them literally found no entry, so context silently dropped the goal AND the
# requirements block, and advance left the checkbox unticked.
sandbox native-execute
mkdir -p .planning/phases/01.1-restore
printf -- '---\nphase: 01.1\nplan: 01\nstatus: complete\ncommits: []\n---\n# Summary\n## Delivered\nported\n' \
  > .planning/phases/01.1-restore/01.1-01-SUMMARY.md
python3 - <<'PY'
import re, pathlib
p = pathlib.Path(".planning/ROADMAP.md"); t = p.read_text()
t = t.replace("- [ ] **Phase 2: UI**", "- [ ] **Phase 01.1: Restore (INSERTED)** - ported substrate\n- [ ] **Phase 2: UI**")
t = t.replace("### Phase 2: UI", "### Phase 01.1: Restore (INSERTED)\n"
              "**Goal**: The substrate comes back from the template.\n"
              "**Status**: pending\n**Requirements**: REQ-02\n\n### Phase 2: UI")
p.write_text(t)
PY
CTX="$("$GSDF" context 01.1)"
hasnt "padded decimal heading is found" "$CTX" "no ROADMAP entry found"
has "decimal phase gets its goal" "$CTX" "The substrate comes back from the template"
has "decimal phase gets its requirements block" "$CTX" "keeps its alias floor below -80 dBFS"
hasnt "phase 1 does not swallow 01.1's entry" "$("$GSDF" context 1)" "comes back from the template"
"$GSDF" phase advance 01.1 >/dev/null
RM="$(cat .planning/ROADMAP.md)"
has "advance ticks a padded decimal checkbox" "$RM" "- [x] **Phase 01.1: Restore (INSERTED)**"
has "advance flips its Status" "$(sed -n '/### Phase 01.1:/,/### Phase 2:/p' .planning/ROADMAP.md)" "**Status**: complete"
hasnt "no fallback comment appended" "$RM" "<!-- gsdf: phase 01.1 complete -->"
hasnt "phase 1's checkbox untouched" "$RM" "- [x] **Phase 1: Drive**"

echo "== 5d. gsdf lint is the plan gate, as a command not a prose instruction =="
cd "$FIX/native-execute"
OUT=$("$GSDF" lint 1)
has "a good phase passes" "$OUT" "phase 01: 1 plan(s) pass all gates"
has "an executed plan is history, not gated" "$OUT" "(1 already-executed plan(s) not gated: 01)"
sandbox native-execute
P=.planning/phases/01-drive/01-02-PLAN.md
sed -i.bak 's|^ *<fails_when>.*$||' $P && rm -f .planning/phases/01-drive/*.bak
"$GSDF" lint 1 >/dev/null 2>&1; is "missing fails_when exits non-zero" "$?" "1"
has "and says which plan and why" "$("$GSDF" lint 1 2>&1)" "not an acceptance test"
sandbox native-execute
sed -i.bak 's/^estimated_tokens: 52000/estimated_tokens: 250000/' $P && rm -f .planning/phases/01-drive/*.bak
has "oversized plan is caught" "$("$GSDF" lint 1 2>&1)" "exceeds the 120000 executor budget"
sandbox native-execute
sed -i.bak 's/^requirements: .*/requirements: []/' $P && rm -f .planning/phases/01-drive/*.bak
has "empty requirements is caught" "$("$GSDF" lint 1 2>&1)" "requirements is empty"
sandbox native-execute
python3 - "$PWD/$P" <<'PY'
import re,sys,pathlib
p=pathlib.Path(sys.argv[1]); t=p.read_text()
p.write_text(re.sub(r"^## Try it.*", "", t, flags=re.S|re.M))
PY
has "missing Try it is caught" "$("$GSDF" lint 1 2>&1)" "the user cannot see the result"

echo "== 6. state read/write tolerance =="
sandbox original-midphase
has "state prints old Current Position" "$("$GSDF" state)" "Phase: 2 of 4 (Gain stage)"
"$GSDF" state note "Bypass is a real bool parameter"
has "note lands under old ### Decisions" "$(sed -n '/### Decisions/,/### Pending/p' .planning/STATE.md)" "Bypass is a real bool parameter"
"$GSDF" state defer "crossfade clamp undecided"
has "defer creates missing heading" "$(cat .planning/STATE.md)" "## Deferred"
"$GSDF" state set status executing
has "set without frontmatter -> comment" "$(cat .planning/STATE.md)" "<!-- gsdf: status=executing -->"
"$GSDF" state position "Phase 02 — executing plan 02-02."
has "position rewrites body" "$("$GSDF" state)" "Phase 02 — executing plan 02-02."
hasnt "position replaced old body" "$("$GSDF" state)" "Phase: 2 of 4"
sandbox core-midphase
"$GSDF" state set status iterating
has "set with frontmatter -> yaml" "$(head -4 .planning/STATE.md)" "status: iterating"
hasnt "frontmatter not duplicated" "$(grep -c '^status:' .planning/STATE.md)" "2"

echo "== 7. iterate log =="
sandbox native-iterate
is "iter count starts at 0" "$("$GSDF" iter count 01)" "0"
"$GSDF" iter start 01 >/dev/null
is "iter start creates the log with no entries" "$("$GSDF" iter count 01)" "0"
has "iter start wrote frontmatter" "$(cat .planning/phases/01-drive/01-ITERATIONS.md)" "status: open"
"$GSDF" iter log 01 "Knob too small -> min 44px [ui/src/knob.css]"
"$GSDF" iter log 01 "DECISION: all knobs use the same scaling rule"
is "iter count" "$("$GSDF" iter count 01)" "2"
has "iter list" "$("$GSDF" iter list 01)" "DECISION: all knobs"
has "iter file has frontmatter" "$(cat .planning/phases/01-drive/01-ITERATIONS.md)" "status: open"
is "still iterate until approved" "$("$GSDF" next)" "iterate 01"
"$GSDF" iter approve 01 >/dev/null
is "approved -> phase complete" "$("$GSDF" next)" "plan 02"

echo "== 7b. iterate work is recoverable even though nothing is committed =="
sandbox native-iterate
git init -q . && git config user.email t@t && git config user.name t
git add -A && git commit -qm base
echo "original" > knob.css && git add knob.css && git commit -qm knob
echo "edited to 44px" > knob.css
"$GSDF" iter log 1 "Knob too small -> 44px [knob.css]"
is "a snapshot ref was parked" "$(git for-each-ref refs/gsdf/ | wc -l | tr -d ' ')" "1"
is "snapshot is not a commit on the branch" "$(git log --oneline | wc -l | tr -d ' ')" "2"
git checkout -- knob.css
is "catastrophe: edit is gone" "$(cat knob.css)" "original"
git stash apply "$(git for-each-ref refs/gsdf/ --format='%(refname)' | head -1)" >/dev/null 2>&1
is "recovered from the snapshot" "$(cat knob.css)" "edited to 44px"

echo "== 7c. concurrent writes do not lose updates =="
sandbox native-iterate
for i in 1 2 3 4 5 6 7 8; do "$GSDF" state defer "deferred item $i" & done; wait
is "8 parallel state defer calls all land" "$(grep -c 'deferred item' .planning/STATE.md | tr -d ' ')" "8"
sandbox native-iterate
for i in 1 2 3 4 5 6 7 8; do "$GSDF" state note "decision $i" & done; wait
is "8 parallel state note calls all land" "$(grep -c 'decision ' .planning/STATE.md | tr -d ' ')" "8"
sandbox native-iterate
for i in 1 2 3 4 5 6 7 8; do "$GSDF" iter log 1 "change $i" & done; wait
is "8 parallel iter log calls all land" "$("$GSDF" iter count 1)" "8"
is "no lock file left in the repo" "$(find .planning -name '*.lock' | wc -l | tr -d ' ')" "0"

echo "== 8. phase advance flips markers in the format it finds =="
sandbox original-midphase
"$GSDF" phase advance >/dev/null
has "advance ticks checkbox" "$(cat .planning/ROADMAP.md)" "- [x] **Phase 2: Gain stage**"
is "advance moves next" "$("$GSDF" next)" "plan 03"
sandbox core-midphase
"$GSDF" phase advance >/dev/null
has "advance flips Status: pending" "$(sed -n '/### Phase 2:/,/### Phase 3:/p' .planning/ROADMAP.md)" "**Status**: complete"
is "advance moves next (core)" "$("$GSDF" next)" "plan 03"

echo "== 8b. approve's real call sequence must not overshoot =="
sandbox native-iterate
# exactly what /gsdf:approve does: stamp the phase approved, THEN advance
"$GSDF" iter approve 1 >/dev/null
"$GSDF" phase advance 1 >/dev/null
is "advance stops at the phase it was given" "$("$GSDF" next)" "plan 02"
is "the next phase was NOT stamped complete" "$(ls .planning/phases/02-*/02-ITERATIONS.md 2>/dev/null | wc -l | tr -d ' ')" "0"
has "phase 01 is complete" "$("$GSDF" phase list)" "| 01 | drive | complete |"
has "phase 02 still needs planning" "$("$GSDF" phase list)" "| 02 | ui | plan |"
# and without an argument it still advances the current phase
sandbox native-iterate
"$GSDF" phase advance >/dev/null
is "bare advance still works" "$("$GSDF" next)" "plan 02"

echo "== 8c. a closed milestone routes to new-project, not to re-planning =="
sandbox native-milestone-done
is "all phases complete" "$("$GSDF" next)" "milestone-done"
mkdir -p .planning/milestones/v1.0
mv .planning/phases/* .planning/milestones/v1.0/
is "phases archived, roadmap left behind -> stale re-plan" "$("$GSDF" next)" "plan 01"
mv .planning/ROADMAP.md .planning/milestones/v1.0/ROADMAP.md
is "roadmap archived too -> new-project" "$("$GSDF" next)" "new-project"
is "nothing was lost" "$(ls .planning/milestones/v1.0/ | wc -l | tr -d ' ')" "3"

echo "== 9. phase dir creates from ROADMAP slug =="
sandbox native-plan
D="$("$GSDF" phase dir 2)"
has "phase dir 2 created" "$D" "phases/02-ui"
is "phase dir exists" "$([ -d "$D" ] && echo yes)" "yes"

echo "== 10. quick numbering continues =="
sandbox original-midphase
mkdir -p .planning/quick/007-existing-thing
Q="$("$GSDF" quick new 'add a version string')"
has "quick continues from highest NNN" "$Q" "quick/008-add-a-version-string"
has "quick list" "$("$GSDF" quick list)" "008-add-a-version-string"

echo "== 11. context budget (spec 10) =="
cd "$FIX/original-midphase"
W=$("$GSDF" context 02 | wc -w | tr -d ' '); T=$((W * 13 / 10))
[ "$T" -lt 2500 ] && ok "context 02 is $T est. tokens (< 2500)" || bad "context token budget" "<2500" "$T"

echo "== 12. errors are one line, non-zero =="
cd "$FIX/native-plan"
"$GSDF" plans 99 >/dev/null 2>"$WORK/e"; is "unknown phase exits non-zero" "$?" "1"
is "error is one line" "$(wc -l < "$WORK/e" | tr -d ' ')" "1"
cd "$FIX/empty"; "$GSDF" state >/dev/null 2>&1; is "no .planning exits non-zero" "$?" "1"

echo "== 12b. verify and findings =="
cd "$FIX/native-iterate"
# NONE CONFIGURED must be exit 2, distinct from both pass (0) and failure (1):
# an unconfigured project claiming success is the bug this command was built for.
T=$(mktemp -d); mkdir -p "$T/.planning/phases"
printf '{"verify":{}}' > "$T/.planning/config.json"
printf '# Roadmap\n\n### Phase 1: X\n**Goal**: x\n' > "$T/.planning/ROADMAP.md"
cd "$T"; OUT=$("$GSDF" verify 1 2>&1); RC=$?
is "verify with nothing configured exits 2" "$RC" "2"
echo "$OUT" | grep -q "NONE CONFIGURED" && ok "verify says NONE CONFIGURED" || bad "verify wording" "NONE CONFIGURED" "$OUT"

# A passing command must be exit 0, a failing one non-zero — the tick has to
# track reality, which it did not when approve printed it from a template.
python3 - "$T/.planning/config.json" <<'PY'
import json,sys; p=sys.argv[1]; d=json.load(open(p)); d["verify"]={"build":"true"}; json.dump(d,open(p,"w"))
PY
"$GSDF" verify 1 >/dev/null 2>&1; is "verify passes when the command passes" "$?" "0"
python3 - "$T/.planning/config.json" <<'PY'
import json,sys; p=sys.argv[1]; d=json.load(open(p)); d["verify"]={"build":"false"}; json.dump(d,open(p,"w"))
PY
"$GSDF" verify 1 >/dev/null 2>&1; is "verify fails when the command fails" "$?" "1"

# findings must match the real line shape "- HH:MM — FINDING: ...", not "^FINDING:".
mkdir -p "$T/.planning/phases/01-x"
printf -- '- 10:00 — FINDING: a check in prose can be forgotten\n- 10:01 — DECISION: not a finding\n' \
  > "$T/.planning/phases/01-x/01-ITERATIONS.md"
OUT=$("$GSDF" findings 1 2>&1)
echo "$OUT" | grep -q "a check in prose can be forgotten" && ok "findings reads FINDING: after the timestamp" \
  || bad "findings anchor" "matched the line" "$OUT"
echo "$OUT" | grep -q "DECISION" && bad "findings picked up a DECISION" "only FINDING:" "$OUT" \
  || ok "findings ignores DECISION: lines"
# phase_files feeds the relevance gate, so a mangled path means the wrong gate runs.
mkdir -p "$T/.planning/phases/01-x"
printf -- '- 10:02 — did a thing [source/Proc.{h,cpp}, ui/App.tsx]\n' \
  >> "$T/.planning/phases/01-x/01-ITERATIONS.md"
OUT=$(cd "$T" && GSDF_BIN="$GSDF" python3 - <<'PY'
import importlib.util, os
from pathlib import Path
g = importlib.util.module_from_spec(importlib.util.spec_from_loader('g', None))
src = open(os.environ["GSDF_BIN"]).read().split("if __name__")[0]
exec(compile(src, 'g', 'exec'), g.__dict__)
print(" ".join(g.phase_files(Path('.planning'), g.find(Path('.planning'), '1'))))
PY
)
echo "$OUT" | grep -q "source/Proc.h" && echo "$OUT" | grep -q "source/Proc.cpp" \
  && ok "phase_files expands {h,cpp} brace groups" \
  || bad "phase_files brace expansion" "source/Proc.h and .cpp" "$OUT"
rm -rf "$T"

echo "== 12c. parameter ABI guard =="
T=$(mktemp -d); mkdir -p "$T/.planning/phases" "$T/source"
printf '{"verify":{},"abi_frozen":true}' > "$T/.planning/config.json"
printf '# Roadmap\n\n### Phase 1: X\n**Goal**: x\n' > "$T/.planning/ROADMAP.md"
printf 'ParameterID { "gain", 1 }\nParameterID { "mix", 1 }\n' > "$T/source/P.cpp"
cd "$T"
OUT=$("$GSDF" params 1 2>&1)
has "params never writes without --write" "$OUT" "no params.lock yet"
[ -e .planning/params.lock ] && bad "read-only params" "no lock" "lock written" || ok "reading params wrote nothing"
"$GSDF" params 1 --write >/dev/null 2>&1
# macOS is case-insensitive: "source" and "Source" are one directory but resolve to
# different strings, so a path-keyed de-dup counted every parameter twice.
N=$(python3 -c "import json;print(len(json.load(open('.planning/params.lock'))))")
is "params.lock counts each parameter once" "$N" "2"
"$GSDF" params 1 >/dev/null 2>&1; is "unchanged ABI passes" "$?" "0"
python3 - <<'PY'
import json, pathlib
f = pathlib.Path('.planning/params.lock'); d = json.loads(f.read_text())
d[0], d[1] = d[1], d[0]; f.write_text(json.dumps(d))
PY
"$GSDF" params 1 >/dev/null 2>&1; is "reordered ABI fails" "$?" "1"
python3 - <<'PY'
import json, pathlib
pathlib.Path('.planning/params.lock').write_text(json.dumps(
    [{'id':'gain','version':1},{'id':'mix','version':1},{'id':'gone','version':1}]))
PY
OUT=$("$GSDF" params 1 2>&1 || true)
case "$OUT" in *REMOVED*) ok "removed parameter is reported";;
              *) bad "removed parameter" "REMOVED" "$OUT";; esac
printf '{"verify":{}}' > .planning/config.json
OUT=$("$GSDF" params 1 2>&1 || true)
case "$OUT" in *"not enforced"*) ok "advisory until abi_frozen";;
              *) bad "abi_frozen gate" "advisory" "$OUT";; esac
cd "$ROOT"; rm -rf "$T"

echo "== 12d. flags never get parsed as a phase number =="
T=$(mktemp -d); mkdir -p "$T/.planning/phases" "$T/source"
printf '{"verify":{}}' > "$T/.planning/config.json"
printf '# Roadmap\n\n### Phase 1: X\n**Goal**: x\n' > "$T/.planning/ROADMAP.md"
printf 'ParameterID { "gain", 1 }\n' > "$T/source/P.cpp"
cd "$T"
# cmd_params prints "re-lock with `gsdf params --write`" on failure, so that exact
# command must work. It used to die with "bad phase: --write".
OUT=$("$GSDF" params --write 2>&1); RC=$?
is "params --write needs no phase number" "$RC" "0"
has "params --write wrote the lock" "$OUT" "1 parameter(s)"
cd "$ROOT"; rm -rf "$T"

echo "== 12e. lint fails a phase with no plans =="
T=$(mktemp -d); mkdir -p "$T/.planning/phases/01-x"
printf '# Roadmap\n\n### Phase 1: X\n**Goal**: x\n' > "$T/.planning/ROADMAP.md"
cd "$T"
OUT=$("$GSDF" lint 1 2>&1); RC=$?
is "lint exits 1 when the planner wrote nothing" "$RC" "1"
has "lint says why" "$OUT" "no PLAN.md files"
cd "$ROOT"; rm -rf "$T"

echo "== 12f. gsdf update (offline parts only) =="
OUT=$(GSDF_REPO="https://example.com/not/github" "$GSDF" update --check 2>&1); RC=$?
is "non-GitHub remote exits non-zero" "$RC" "1"
has "non-GitHub remote is one clear line" "$OUT" "not a GitHub URL"
is "that error is one line" "$(printf '%s' "$OUT" | wc -l | tr -d ' ')" "0"
OUT=$(GSDF_BIN="$GSDF" python3 - <<'PY2'
import importlib.util, os
g = importlib.util.module_from_spec(importlib.util.spec_from_loader('g', None))
exec(compile(open(os.environ["GSDF_BIN"]).read().split("if __name__")[0], 'g', 'exec'), g.__dict__)
print("cmp", g.vtuple("1.10.0") > g.vtuple("1.9.0"), g.vtuple("1.0.0") > g.vtuple("1.0.0"))
print("url", g.raw_url("bin/gsdf"))
PY2
)
has "1.10.0 sorts above 1.9.0, not below" "$OUT" "cmp True False"
has "raw url is derived from the .git remote" "$OUT" "raw.githubusercontent.com/daftsins-star/gsdf/main/bin/gsdf"
# update must work with no .planning/ -- it is not project state
cd "$FIX/empty"
OUT=$(GSDF_REPO="https://example.com/not/github" "$GSDF" update --check 2>&1)
hasnt "update does not demand a .planning/" "$OUT" "no .planning/ found"
cd "$ROOT"

echo "== 12g. dependency cycles never become a parallel wave =="
T=$(mktemp -d); mkdir -p "$T/.planning/phases/01-a"
printf '# Roadmap\n\n### Phase 1: A\n' > "$T/.planning/ROADMAP.md"
mkplan() {  # mkplan <id> <depends_on>
  printf -- '---\nphase: 01\nplan: %s\ndepends_on: [%s]\nestimated_tokens: 5000\nrequirements: [REQ-1]\n---\n# p\n<task><verify>true</verify><fails_when>x</fails_when><done>y</done></task>\n## Try it\nrun it\n' \
    "$1" "$2" > "$T/.planning/phases/01-a/01-$1-PLAN.md"
}
cd "$T"
mkplan 01 01-02; mkplan 02 01-01
OUT=$("$GSDF" lint 1 2>&1); RC=$?
is "lint exits 1 on a circular depends_on" "$RC" "1"
has "lint names the cycle" "$OUT" "circular depends_on among 01, 02"
# waves() breaks the deadlock by emitting one layer, which is exactly why lint must catch it
is "waves still terminates on a cycle" "$("$GSDF" waves 1)" '[["01", "02"]]'
rm "$T/.planning/phases/01-a/01-02-PLAN.md"; mkplan 01 01-01
has "lint catches a self-dependency" "$("$GSDF" lint 1 2>&1)" "depends_on lists itself"
mkplan 01 ""; mkplan 02 01-01
OUT=$("$GSDF" lint 1 2>&1); RC=$?
is "a real dependency chain still passes" "$RC" "0"
is "and still orders into two waves" "$("$GSDF" waves 1)" '[["01"], ["02"]]'
cd "$ROOT"; rm -rf "$T"

echo "== 12h. an unknown flag is an error, not a silent current-phase =="
cd "$FIX/original-midphase"
OUT=$("$GSDF" context --phase 2 2>&1); RC=$?
is "unknown option exits non-zero" "$RC" "1"
has "unknown option names the flag" "$OUT" "unknown option: --phase"
hasnt "unknown option did not print a phase" "$OUT" "## Project"
cd "$ROOT"

echo "== 12i. the update receipt follows the install, not the CLI file =="
OUT=$(GSDF_BIN="$GSDF" python3 - <<'PY2'
import importlib.util, os
from pathlib import Path
g = importlib.util.module_from_spec(importlib.util.spec_from_loader('g', None))
src = open(os.environ["GSDF_BIN"]).read().split("if __name__")[0]
g.__dict__["__file__"] = os.environ["GSDF_BIN"]
exec(compile(src, 'g', 'exec'), g.__dict__)
# Run from a source checkout: install_root() is None, so the receipt must name the
# GLOBAL install -- not bin/ inside the repo, which would be untracked junk AND would
# leave the install that was actually updated holding a stale receipt.
print("root", g.install_root())
print("receipt", g.receipt_file())
PY2
)
has "a source checkout has no install root" "$OUT" "root None"
has "receipt targets the global install" "$OUT" "receipt $HOME/.claude/bin/gsdf-install.json"
hasnt "receipt is never written inside the repo" "$OUT" "$ROOT/bin/gsdf-install.json"

echo "== 12j. state values are data, never regex replacement templates =="
T=$(mktemp -d); mkdir -p "$T/.planning/phases"
printf '# Roadmap\n\n### Phase 1: X\n' > "$T/.planning/ROADMAP.md"
cd "$T"
# Overwriting an EXISTING key took the re.sub path, where the value was the replacement
# TEMPLATE: "C:\temp\new" was stored as "C:<tab>emp", "\1" crashed with a traceback,
# and "\g<0>" injected the whole matched line back into the file.
for V in 'a\1b' 'C:\temp\new' 'x\g<0>y'; do
  printf -- '---\nphase: 01\nstatus: idle\n---\n# State\n' > .planning/STATE.md
  OUT=$("$GSDF" state set status "$V" 2>&1); RC=$?
  is "state set stores '$V' verbatim" "$(grep '^status:' .planning/STATE.md)" "status: $V"
  is "state set '$V' exits 0" "$RC" "0"
  hasnt "state set '$V' printed no traceback" "$OUT" "Traceback"
done
# the no-frontmatter branch needs its \1 group to still work
printf '# State\n\nprose\n' > .planning/STATE.md
"$GSDF" state set phase 01 >/dev/null 2>&1
has "comment marker lands after the heading" "$(cat .planning/STATE.md)" "<!-- gsdf: phase=01 -->"
"$GSDF" state set phase 'C:\temp' >/dev/null 2>&1
has "and overwriting it keeps the value verbatim" "$(cat .planning/STATE.md)" "<!-- gsdf: phase=C:\temp -->"
cd "$ROOT"; rm -rf "$T"

echo "== 12k. errors stay one line, even unexpected ones =="
OUT=$("$GSDF" update --forse 2>&1); RC=$?
is "unknown update flag exits non-zero" "$RC" "1"
has "unknown update flag names itself" "$OUT" "unknown option: --forse"
is "and is one line" "$(printf '%s' "$OUT" | wc -l | tr -d ' ')" "0"

echo "== 12l. a malformed verify entry is reported, never run =="
T=$(mktemp -d); mkdir -p "$T/.planning/phases"
printf '# Roadmap\n\n### Phase 1: A\n' > "$T/.planning/ROADMAP.md"
printf '{"verify":{"build":42,"test":"true"}}' > "$T/.planning/config.json"
cd "$T"
OUT=$("$GSDF" verify 1 2>&1); RC=$?
is "a non-string verify entry does not crash" "$RC" "0"
hasnt "no traceback" "$OUT" "Traceback"
has "the bad entry is named, not silently dropped" "$OUT" "ignoring verify.build"
has "the good one still runs" "$OUT" "verify: 1/1 passed"
cd "$ROOT"; rm -rf "$T"

echo "== 12m. an annotated tag resolves to its COMMIT, not the tag object =="
# `git ls-remote --tags` prints two lines for an annotated tag: the tag OBJECT's sha, and
# the peeled "^{}" line carrying the commit. Taking the first (what --refs leaves you with)
# means the sha never matches a receipt, so every check reports "the ref has moved" and
# offers an update that changes nothing. Stub git so this needs no network.
T=$(mktemp -d); mkdir -p "$T/bin"
cat > "$T/bin/git" <<'GIT'
#!/bin/sh
case "$*" in
  *"ls-remote --tags"*)
    echo "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa	refs/tags/v1.0.0"
    echo "cccccccccccccccccccccccccccccccccccccccc	refs/tags/v1.0.0^{}"
    echo "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb	refs/tags/v1.2.0"
    echo "dddddddddddddddddddddddddddddddddddddddd	refs/tags/v1.2.0^{}"
    echo "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee	refs/tags/not-a-version"
    ;;
  *) exit 1 ;;
esac
GIT
chmod +x "$T/bin/git"
OUT=$(PATH="$T/bin:$PATH" GSDF_BIN="$GSDF" python3 - <<'PY2'
import importlib.util, os
g = importlib.util.module_from_spec(importlib.util.spec_from_loader('g', None))
g.__dict__["__file__"] = os.environ["GSDF_BIN"]
exec(compile(open(os.environ["GSDF_BIN"]).read().split("if __name__")[0], 'g', 'exec'), g.__dict__)
for v, n, s in g.remote_tags(): print(n, s[:4])
PY2
)
is "newest tag first, peeled commit not tag object" "$(printf '%s' "$OUT" | head -1)" "v1.2.0 dddd"
has "older tag also peeled" "$OUT" "v1.0.0 cccc"
hasnt "the tag object sha is never used" "$OUT" "aaaa"
hasnt "nor the newer tag's object sha" "$OUT" "bbbb"
hasnt "a non-version tag is ignored" "$OUT" "not-a-version"
rm -rf "$T"

echo "== 12n. the bug log: costs nothing to write, survives everything =="
B=$(mktemp -d); export GSDF_BUGLOG="$B/bugs.jsonl"
is "empty log is not an error" "$("$GSDF" bugs | head -1 | cut -d' ' -f1-3)" "no bugs recorded"
"$GSDF" bug "lint passed a phase with empty requirements" >/dev/null
"$GSDF" bug "Lint passed a phase with EMPTY requirements" >/dev/null
has "two spellings of one bug group together" "$("$GSDF" bugs)" "[2x] report"
"$GSDF" bug >/dev/null 2>&1; is "no text is a usage error" "$?" "1"

# The crash path is the whole point of the log, so it must be tested with an INJECTED
# fault -- not with a real bug, which stops being a crash the moment it is fixed (this
# test previously leaned on a params.lock KeyError, and silently stopped testing
# anything when that got its own one-line error).
cp "$GSDF" "$B/gsdf-crash"
perl -pi -e 's/^def cmd_next\(pl\):/def cmd_next(pl):\n    raise RuntimeError("injected fault")/' "$B/gsdf-crash"
chmod +x "$B/gsdf-crash"
OUT=$(cd "$FIX/native-plan" && "$B/gsdf-crash" next 2>&1); RC=$?
is "a crash exits non-zero" "$RC" "1"
hasnt "a crash prints no traceback" "$OUT" "Traceback"
has "a crash says it was recorded" "$OUT" "recorded"
OUT=$("$GSDF" bugs)
has "the crash recorded itself, unprompted" "$OUT" "[1x] crash"
has "with the exception" "$OUT" "RuntimeError: injected fault"
has "with the function and line that raised" "$OUT" "cmd_next:"
has "and the command that caused it" "$OUT" "gsdf next"
# GSDF_DEBUG must still hand a human the full traceback
has "GSDF_DEBUG=1 restores the traceback" "$(cd "$FIX/native-plan" && GSDF_DEBUG=1 "$B/gsdf-crash" next 2>&1)" "Traceback"

BEFORE=$(wc -l < "$GSDF_BUGLOG" | tr -d ' ')
for i in 1 2 3 4 5 6 7 8; do "$GSDF" bug "concurrent $i" >/dev/null & done; wait
N=$(python3 -c "
import json,os
print(sum(1 for l in open(os.environ['GSDF_BUGLOG']) if json.loads(l)))")
is "8 concurrent writes all land and all parse" "$N" "$((BEFORE + 8))"
TOTAL=$N
"$GSDF" bugs --clear >/dev/null
is "cleared" "$("$GSDF" bugs | head -1 | cut -d' ' -f1-3)" "no bugs recorded"
is "but archived, not lost" "$(wc -l < "$B/bugs.archive.jsonl" | tr -d ' ')" "$TOTAL"
printf 'not json at all\n' >> "$GSDF_BUGLOG"
"$GSDF" bug "after the corruption" >/dev/null
has "a corrupt line is skipped, not fatal" "$("$GSDF" bugs)" "after the corruption"
cd "$FIX/empty"
hasnt "bug needs no .planning" "$("$GSDF" bug "from a bare dir" 2>&1)" "no .planning/"
cd "$ROOT"; unset GSDF_BUGLOG; rm -rf "$B"

echo "== 12o. state writers refuse an empty entry =="
T=$(mktemp -d); mkdir -p "$T/.planning/phases"
printf '# Roadmap\n\n### Phase 1: A\n' > "$T/.planning/ROADMAP.md"
printf -- '---\nphase: 01\n---\n# State\n\n## Position\n\nx\n' > "$T/.planning/STATE.md"
cd "$T"
# execute.md says to run `state defer` once per Deferred bullet; a phase that deferred
# nothing used to write "- <date> — " into the file a human reads.
for S in defer note position; do
  "$GSDF" state $S >/dev/null 2>&1
  is "state $S with no text exits 1" "$?" "1"
done
"$GSDF" state set k >/dev/null 2>&1; is "state set with no value exits 1" "$?" "1"
hasnt "STATE.md gained no empty bullet" "$(cat .planning/STATE.md)" "— \n"
is "STATE.md is untouched" "$(grep -c '^- ' .planning/STATE.md)" "0"
"$GSDF" state defer "a real item" >/dev/null
has "a real entry still writes" "$(cat .planning/STATE.md)" "a real item"
cd "$ROOT"; rm -rf "$T"

echo "== 12p. trace: what a real end-to-end run is for =="
TR=$(mktemp -d); export GSDF_TRACE_ON="$TR/on" GSDF_TRACE_FILE="$TR/trace.jsonl"
is "nothing recorded before it is switched on" "$("$GSDF" trace show)" "no trace recorded — \`gsdf trace on\`, run a phase, come back"
cd "$FIX/native-plan"; "$GSDF" next >/dev/null          # must NOT be recorded
cd "$ROOT"
is "still nothing while off" "$([ -f "$GSDF_TRACE_FILE" ] && wc -l < "$GSDF_TRACE_FILE" | tr -d ' ' || echo 0)" "0"
"$GSDF" trace on >/dev/null
W=$(mktemp -d); cp -R "$FIX/native-iterate" "$W/p"; cd "$W/p"
# a correct approve sequence
"$GSDF" lint 1 >/dev/null 2>&1; "$GSDF" rebuild >/dev/null 2>&1; "$GSDF" tryit 1 >/dev/null 2>&1; "$GSDF" iter start 1 >/dev/null 2>&1
"$GSDF" verify 1 >/dev/null 2>&1; "$GSDF" findings 1 >/dev/null 2>&1; "$GSDF" phase advance 1 >/dev/null 2>&1
OUT=$("$GSDF" trace show)
has "a correct run passes the verify-gate rule" "$OUT" "ok   approve ran its verify gate"
has "and the findings rule" "$OUT" "ok   approve collated findings"
has "and the lint rule" "$OUT" "ok   plans were linted"
has "and the rebuild-before-handoff rule" "$OUT" "ok   rebuilt before the handoff"
hasnt "no rule reports MISS on a correct run" "$OUT" "MISS"
has "the call sequence itself is shown" "$OUT" "phase advance 1"
hasnt "trace show does not record itself" "$OUT" "trace show"
# a run that skips the gates -- the failure no static read can see
"$GSDF" trace on >/dev/null                              # truncates
cd "$W/p"; "$GSDF" tryit 1 >/dev/null 2>&1; "$GSDF" phase advance 1 >/dev/null 2>&1
OUT=$("$GSDF" trace show)
has "a skipped verify gate is caught" "$OUT" "MISS approve ran its verify gate"
has "and it says which step was skipped" "$OUT" "approve.md step 1 was skipped"
# exit codes are recorded, not just calls
"$GSDF" trace on >/dev/null; cd "$W/p"; "$GSDF" context 99 >/dev/null 2>&1
has "a failing call records its exit code" "$("$GSDF" trace show)" "exit 1"
"$GSDF" trace off >/dev/null
cd "$W/p"; "$GSDF" next >/dev/null 2>&1
BEFORE=$(wc -l < "$GSDF_TRACE_FILE" | tr -d ' ')
cd "$W/p"; "$GSDF" next >/dev/null 2>&1
is "off means off" "$(wc -l < "$GSDF_TRACE_FILE" | tr -d ' ')" "$BEFORE"
cd "$ROOT"; unset GSDF_TRACE_ON GSDF_TRACE_FILE; rm -rf "$TR" "$W"

echo "== 12z. field reports from gsdf-bugs.jsonl, each reproduced =="
# Every case here is a report from real use. Each was a silent wrong answer, not a crash.
mkfx() { T=$(mktemp -d); mkdir -p "$T/.planning/phases"; cd "$T"
  printf '# Roadmap\n\n### Phase 1: One\n**Goal**: a\n\n### Phase 2: Two\n**Goal**: b\n\n### Phase 3: Three\n**Goal**: c\n' > .planning/ROADMAP.md
  printf '{"verify":{}}' > .planning/config.json; }
plan() { printf -- '---\nphase: %s\nplan: %s\nestimated_tokens: 1000\nrequirements: [X-1]\n---\n<task id="1"><verify>true</verify><fails_when>x</fails_when><done>d</done></task>\n## Try it\nx\n' "$2" "$3" > "$1"; }

# project_code: GSD names dirs MS-22-slug, files stay 22-01-PLAN.md
mkfx; printf '{"verify":{},"project_code":"MS"}' > .planning/config.json
mkdir -p .planning/phases/MS-01-one; plan .planning/phases/MS-01-one/01-01-PLAN.md 01 01
is "project_code dir: plans are found" "$("$GSDF" plans 1 | python3 -c 'import json,sys;print(len(json.load(sys.stdin)))')" "1"
D=$("$GSDF" phase dir 2); has "project_code dir: new phase dir is prefixed" "$D" "/MS-02-two"
hasnt "project_code dir: no unprefixed twin" "$(ls .planning/phases)" "02-two
"
mkdir -p .planning/phases/01-one-stray
has "project_code dir beats an unprefixed duplicate" "$("$GSDF" phase list 2>/dev/null)" "| 01 | one | execute | 1 |"
cd "$ROOT"; rm -rf "$T"

# lint: nested estimate.tokens, and the <tasks> container is not a task
mkfx; mkdir -p .planning/phases/01-one
printf -- '---\nphase: 01\nplan: 01\nrequirements: [X-1]\nestimate:\n  tokens: 70000\n  confidence: low\n---\n<tasks>\n<task type="auto"><verify><automated>true</automated></verify><fails_when>x</fails_when><done>d</done></task>\n</tasks>\n## Try it\nx\n' > .planning/phases/01-one/01-01-PLAN.md
OUT=$("$GSDF" lint 1 2>&1)
hasnt "lint reads nested estimate.tokens" "$OUT" "no estimated_tokens"
hasnt "lint does not count <tasks> as a task" "$OUT" "has no <done>"
# verify: <automated> children are the commands, not the XML around them
printf -- '---\nphase: 01\nplan: 02\n---\n<verify>\n  <automated>true</automated>\n  <automated>exit 3</automated>\n</verify>\n' > .planning/phases/01-one/01-02-PLAN.md
OUT=$("$GSDF" verify 1 2>&1)
hasnt "verify never hands tags to the shell" "$OUT" "syntax error"
has "verify runs each <automated> command" "$OUT" "verify: 1/2 passed"
cd "$ROOT"; rm -rf "$T"

# next: an executed-but-unapproved phase the user has moved past is not "current"
mkfx; mkdir -p .planning/phases/01-one .planning/phases/02-two
plan .planning/phases/01-one/01-01-PLAN.md 01 01; printf -- '---\nstatus: complete\n---\n' > .planning/phases/01-one/01-01-SUMMARY.md
plan .planning/phases/02-two/02-01-PLAN.md 02 01
is "next skips a phase that was moved past" "$("$GSDF" next 2>/dev/null)" "execute 02"
has "next says why" "$("$GSDF" next 2>&1 >/dev/null)" "phase 01 was executed but never approved"
rm .planning/phases/02-two/02-01-PLAN.md
is "an unapproved phase with nothing after it is still current" "$("$GSDF" next 2>/dev/null)" "iterate 01"
# advance rewrites the GSD-era keys it used to leave stale
printf -- '---\ncurrent_phase: 01\ncurrent_phase_name: One\nprogress:\n  total_phases: 9\n  completed_phases: 0\n  percent: 0\n---\n# State\n' > .planning/STATE.md
has "state flags a stale frontmatter key" "$("$GSDF" state)" "total_phases=9 (is 3)"
"$GSDF" phase advance 1 >/dev/null
ST=$(cat .planning/STATE.md)
has "advance syncs current_phase" "$ST" "current_phase: 02"
has "advance syncs current_phase_name" "$ST" "current_phase_name: Two"
has "advance syncs nested completed_phases" "$ST" "  completed_phases: 1"
has "advance syncs nested total_phases" "$ST" "  total_phases: 3"
hasnt "state no longer reports stale keys" "$("$GSDF" state)" "STALE"
cd "$ROOT"; rm -rf "$T"

# params: named constants, vendored code, runtime ids, an external command, an empty lock
mkfx; mkdir -p source plugin/JUCE/examples
cat > source/Params.h <<'CPP'
// ParameterID { commentedOut, kVersion } is documentation, not a parameter
inline constexpr int kVersion = 1;
inline constexpr int kVersionB = 2;
inline constexpr const char* tonalCentre = "tonalCentre";
inline constexpr const char* strum = "strum";
auto a = ParameterID { tonalCentre, kVersion };
auto b = ParameterID { strum, kVersionB };
auto c = juce::ParameterID { "mix", 1 };
CPP
printf 'ParameterID { "gain", 1 }\n' > plugin/JUCE/examples/Demo.h
OUT=$("$GSDF" params --write 2>&1)
has "params resolves named constants" "$OUT" "3 parameter(s)"
python3 -c "import json;d=json.load(open('.planning/params.lock'));assert [x['id'] for x in d]==['tonalCentre','strum','mix'] and d[1]['version']==2" \
  && ok "params: ids, order and versions from constants; vendored JUCE skipped" || bad "params lock" "tonalCentre,strum,mix" "$(cat .planning/params.lock)"
printf 'auto pid = [] (const std::string& id) { return juce::ParameterID { juce::String (id), kVersion }; };\n' > source/Gen.cpp
OUT=$("$GSDF" params --write 2>&1); RC=$?
is "params refuses a lock it cannot fill" "$RC" "1"
has "params names the runtime id" "$OUT" "source/Gen.cpp:1"
cat > .planning/config.json <<'JSON'
{"verify":{},"params_cmd":"printf 's1_alive 1\\ns1_tune 1\\n'"}
JSON
has "params_cmd is the source when set" "$("$GSDF" params --write 2>&1)" "2 parameter(s) from params_cmd"
printf '### Phase 1: One\n' > .planning/ROADMAP.md; mkdir -p .planning/phases/01-one
printf -- '---\nstatus: approved\n---\n' > .planning/phases/01-one/01-ITERATIONS.md
has "params works on a finished milestone" "$("$GSDF" params 2>&1)" "2 parameter(s)"
printf '[]\n' > .planning/params.lock
has "an empty lock is reported, not trusted" "$("$GSDF" params 2>&1)" "params.lock is empty"
cd "$ROOT"; rm -rf "$T"

# --help after a subcommand is help, never an argument
B=$(mktemp -d); export GSDF_BUGLOG="$B/bugs.jsonl"
has "bug --help prints usage" "$("$GSDF" bug --help)" "usage: gsdf bug"
[ -e "$B/bugs.jsonl" ] && bad "bug --help" "no record" "recorded" || ok "bug --help records nothing"
cd "$B"; OUT=$("$GSDF" init --help 2>&1)
[ -d "$B/.planning" ] && bad "init --help" "no project" "scaffolded one" || ok "init --help scaffolds nothing"
has "help lists per-command usage" "$("$GSDF" help)" "gsdf params [N] [--write]"
# bugs: stable ids, retire one, count for a hook, count in --version
"$GSDF" bug "alpha is broken" >/dev/null; "$GSDF" bug "beta is broken" >/dev/null
is "--count is one line" "$("$GSDF" bugs --count | wc -l | tr -d ' ')" "1"
has "--version shows open bugs" "$("$GSDF" --version)" "2 open bug report(s)"
ID=$("$GSDF" bugs | grep "alpha" | sed 's/^#\([0-9a-f]*\).*/\1/')
has "--fixed retires one" "$("$GSDF" bugs --fixed "$ID" "abc1234")" "1 open"
hasnt "the retired one is gone" "$("$GSDF" bugs)" "alpha"
has "the other one stays" "$("$GSDF" bugs)" "beta"
has "archive records what fixed it" "$(cat "$B/bugs.archive.jsonl")" '"fix": "abc1234"'
ID=$("$GSDF" bugs | grep "beta" | sed 's/^#\([0-9a-f]*\).*/\1/'); "$GSDF" bugs --fixed "$ID" >/dev/null
is "--count is silent with nothing open" "$("$GSDF" bugs --count)" ""
cd "$ROOT"; unset GSDF_BUGLOG; rm -rf "$B"

# context: the two sections that grow with a project stay inside their budget
mkfx; mkdir -p .planning/phases/01-one .planning/phases/02-two
python3 -c '
from pathlib import Path
w = " ".join(["word"] * 60)
Path(".planning/STATE.md").write_text("# State\n\n## Decisions\n\n" + "\n".join("- D%d: %s" % (i, w) for i in range(20)) + "\n")
for i in range(6):
    Path(".planning/phases/01-one/01-%02d-SUMMARY.md" % i).write_text(
        "# S\n\n## Delivered\n\n" + "\n".join("- **claim %d.%d** %s" % (i, j, w) for j in range(8)) + "\n")
'
OUT=$("$GSDF" context 2)
W=$(printf '%s' "$OUT" | wc -w | tr -d ' ')
[ "$W" -lt 1100 ] && ok "context of a long-running project stays bounded ($W words)" || bad "context budget" "< 1100 words" "$W"
has "the newest decision survives" "$OUT" "- D19:"
has "dropped decisions are counted, not hidden" "$OUT" "older — STATE.md ## Decisions"
has "previous phase keeps the bold claim" "$OUT" "claim 0.0"
cd "$ROOT"; rm -rf "$T"

echo "== 12q. cfg: settings are one validated table =="
mkfx
OUT=$("$GSDF" cfg)
for k in auto plain_language phases_per_milestone ui_first ui_style research commit_docs rebuild; do
  has "cfg lists $k" "$OUT" "$k"
done
is "auto defaults on (old or unconfigured projects)" "$("$GSDF" cfg auto)" "on"
is "plain language defaults on" "$("$GSDF" cfg plain_language)" "on"
is "ui_style defaults to the GSDF guide" "$("$GSDF" cfg ui_style)" "gsdf"
"$GSDF" cfg auto no >/dev/null; is "cfg sets a bool; no is off" "$("$GSDF" cfg auto)" "off"
"$GSDF" cfg auto on >/dev/null; is "on is on" "$("$GSDF" cfg auto)" "on"
"$GSDF" cfg auto maybe >/dev/null 2>&1; is "a bad bool exits 1" "$?" "1"
"$GSDF" cfg phases_per_milestone 0 >/dev/null 2>&1; is "phases 0 refused" "$?" "1"
"$GSDF" cfg research sometimes >/dev/null 2>&1; is "a bad enum refused" "$?" "1"
"$GSDF" cfg colour red >/dev/null 2>&1; is "an unknown setting exits 1" "$?" "1"
"$GSDF" cfg phases_per_milestone 6 >/dev/null
is "cfg keeps other keys" "$(python3 -c 'import json;c=json.load(open(".planning/config.json"));print(c["verify"], c["phases_per_milestone"])')" "{} 6"
printf '{"verify":{},"auto":"yes"}' > .planning/config.json
is "a hand-mistyped value falls back to the default" "$("$GSDF" cfg auto)" "on"
printf '{not json' > .planning/config.json
"$GSDF" cfg auto on >/dev/null 2>&1; is "cfg refuses to overwrite broken JSON" "$?" "1"
is "and leaves it untouched" "$(cat .planning/config.json)" "{not json"
cd "$ROOT"; rm -rf "$T"

echo "== 12r. rebuild: detected, quiet on success, honest on failure =="
mkfx
mkdir ui; printf '{"scripts":{"build":"vite build"}}' > ui/package.json
printf 'project(Foo)\njuce_add_plugin(Foo COPY_PLUGIN_AFTER_BUILD TRUE)\n' > CMakeLists.txt
OUT=$("$GSDF" cfg)
has "plugin rebuild builds the UI first" "$OUT" "(cd ui && npm run build) && "
has "then configures and builds the plugin" "$OUT" "cmake --build build --config Release"
"$GSDF" cfg rebuild "echo built > marker" >/dev/null
OUT=$("$GSDF" rebuild); is "rebuild exits 0" "$?" "0"
has "success is one line" "$OUT" "rebuilt and installed"
is "it runs from the repo root" "$(cat marker)" "built"
hasnt "no install warning when the flag is set" "$OUT" "warning"
mkdir -p sub; cd sub; "$GSDF" rebuild >/dev/null; cd ..; is "even when called from a subdirectory" "$([ -f sub/marker ] && echo sub || echo root)" "root"
"$GSDF" cfg rebuild "echo boom; exit 3" >/dev/null
OUT=$("$GSDF" rebuild); is "a failed rebuild exits 1" "$?" "1"
has "and shows the tail" "$OUT" "boom"
has "and says FAILED" "$OUT" "rebuild FAILED (exit 3"
printf 'project(Foo)\njuce_add_plugin(Foo)\n' > CMakeLists.txt; "$GSDF" cfg rebuild "true" >/dev/null
has "a plugin that will not install is warned about" "$("$GSDF" rebuild)" "does not install it"
cd "$ROOT"; rm -rf "$T"
mkfx; printf '{"scripts":{"build":"electron-vite build"}}' > package.json
is "an app rebuild is its npm build" "$(python3 -c 'import sys;sys.argv=["x"];exec(open("'"$GSDF"'").read().split("if __name__")[0]);print(detect(Path(".")).get("rebuild"))')" "npm run build"
rm package.json
"$GSDF" rebuild >/dev/null 2>&1; is "nothing to rebuild with exits 1" "$?" "1"
cd "$ROOT"; rm -rf "$T"

echo "== 12s. lint: a Try-it never tells the user to build =="
mkfx; mkdir -p .planning/phases/01-one; plan .planning/phases/01-one/01-01-PLAN.md 01 01
"$GSDF" lint 1 >/dev/null; is "a plain Try-it passes" "$?" "0"
printf '## Try it\nRun cmake --build build, then open the plugin\n' >> .planning/phases/01-one/01-01-PLAN.md
python3 - <<'PY'
from pathlib import Path
f = Path(".planning/phases/01-one/01-01-PLAN.md"); t = f.read_text()
f.write_text(t.replace("## Try it\nx\n", "", 1))
PY
OUT=$("$GSDF" lint 1); is "a build step in Try-it fails lint" "$?" "1"
has "and names the command" "$OUT" "cmake --build"
plan .planning/phases/01-one/01-01-PLAN.md 01 01
sed -i.bak 's/^x$/Make sure the knob turns, then npm run dev in ui/' .planning/phases/01-one/01-01-PLAN.md
has "npm run dev counts too" "$("$GSDF" lint 1)" "npm run dev"
sed -i.bak 's/^Make sure.*$/Make sure the knob turns smoothly/' .planning/phases/01-one/01-01-PLAN.md
"$GSDF" lint 1 >/dev/null; is "the English word make does not" "$?" "0"
cd "$ROOT"; rm -rf "$T"

echo "== 12t. statusline: always the folder, never a failure =="
SL(){ printf '%s' "$1" | GSDF_UPDATE_CACHE="$UC" "$GSDF" statusline; }
UC="$WORK/uc.json"; rm -f "$UC"
OUT=$(SL '{"model":{"display_name":"Claude Opus 5.5"},"workspace":{"current_dir":"'"$FIX/native-iterate"'"},"context_window":{"remaining_percentage":70}}')
has "model, without the Claude prefix" "$OUT" "Opus 5.5"
has "the folder name" "$OUT" "native-iterate"
has "the phase and its state" "$OUT" "phase 01 iterate"
has "the context meter" "$OUT" "36%"
hasnt "no update arrow without a newer release" "$OUT" "gsdf:update"
OUT=$(SL '{"workspace":{"current_dir":"'"$FIX/empty"'"}}'); has "a folder with no project still shows its name" "$OUT" "empty"
hasnt "and no phase" "$OUT" "phase"
OUT=$(SL 'not json'); is "garbage in still renders, exit 0" "$?" "0"
has "with the current folder" "$OUT" "$(basename "$PWD")"
echo '{"latest":"99.0.0","checked":"2000-01-01T00:00:00"}' > "$UC"
has "a newer release shows the arrow" "$(SL '{}')" "⬆ /gsdf:update"
echo '{"latest":"0.1.0","checked":"2000-01-01T00:00:00"}' > "$UC"
hasnt "an older one does not" "$(SL '{}')" "gsdf:update"
echo '{"latest":"99.0.0","checked":"'"$(date +%Y-%m-%dT%H:%M:%S)"'"}' > "$UC"
S=$(python3 -c "
import subprocess,time,os
t=time.time(); subprocess.run(['$GSDF','update','--bg'],env=dict(os.environ,GSDF_UPDATE_CACHE='$UC')); print(int((time.time()-t)*1000))")
lt_ms(){ [ "$1" -lt "$2" ] && ok "$3 ($1 ms)" || bad "$3" "< $2 ms" "$1 ms"; }
lt_ms "$S" 300 "update --bg returns at once"
is "and a fresh check is not repeated" "$(cat "$UC")" '{"latest":"99.0.0","checked":"'"$(python3 -c "import json;print(json.load(open('$UC'))['checked'])")"'"}'
rm -f "$UC"

echo "== 13. speed (spec 10: < 100 ms per call) =="
cd "$FIX/original-midphase"
S=$(python3 -c "
import subprocess,time
t=time.time()
for _ in range(10): subprocess.run(['$GSDF','context','02'],capture_output=True)
print(int((time.time()-t)*100))")
[ "$S" -lt 100 ] && ok "context avg ${S} ms (< 100 ms)" || bad "per-call speed" "<100ms" "${S}ms"

echo
echo "passed: $PASS   failed: $FAIL"
[ "$FAIL" -eq 0 ]

# GSDF rules — every project, every change

These exist because the same failure kept happening across projects: a symptom came back,
got a narrower patch or a looser check, and the next bug with the same cause arrived days later.
The rules marked **[gate]** are enforced by `gsdf`; the rest are checked at the approve review.

1. **Find the cause before you change code.** A fix names what in the code was wrong — the
   mechanism — not what the user saw. Hedged causes ("seems", "may", "not confirmed") are not
   causes. **[gate]** `gsdf fix done --cause`.
2. **Reproduce first.** A fix starts from a check that fails *because of the bug* and ends with
   that check passing. A plan's checks must fail before its work starts.
   **[gate]** `gsdf fix start --check`, `gsdf red <plan>`.
3. **Fix the class, not the instance.** Ask where else the same cause can live and check those
   places; the test covers the bug's family (several inputs of the same shape, at least one not
   from the report). **[gate]** `gsdf fix done --family`.
4. **Third strike stops patching.** A third fix in the same area means the design is wrong. Stop,
   review the root cause with the user, change the design. **[gate]** `gsdf fix start` exits 3.
5. **Never move the gate to pass.** No threshold loosened, test skipped or hidden, expected value
   rewritten or golden file regenerated in the same change as the code it judges. Protected files
   change only with the user's OK. **[gate]** `gsdf protect`, `gsdf verify`.
6. **No constant without a source.** Every tuning number cites a spec, a measurement or a
   derivation in a comment next to it. "Tuned", "empirical", "fudge", "provisional" are flags. A value the owner chose by listening,
   written by `gsdf tune bake`, has the source `set by ear, <date>, tuning session N`.
7. **No special case for one scenario.** No branch on one host, sample rate, block size, device,
   browser, file name or count to make a symptom go away. If the general code can't handle the
   case, the general code is wrong.
8. **A check must be able to fail.** Every new check is run once against a deliberate break
   before it is trusted.
9. **One fix, one place.** A problem shared by several products is fixed in the shared core, and
   every product gets it from there. Copy-pasted fixes drift.
10. **Build on what exists.** Before writing a component, look for it in the project, the shared
    core and the libraries already in use. Rewrite from a reference's behaviour, not by
    translating messy old code.
11. **Small, honest summaries.** Say what was proven and how; say what wasn't. "Needs a human
    check" is a fine answer; a confident guess is not.

## How GSDF itself behaves
- **Research before asking.** Look it up (project, docs, the web) before asking the user anything.
  Every question carries a recommended answer, explained in the user's terms, so "go with the
  recommendation" is always safe.
- **One commit per phase**, made at approve, in the user's voice: lowercase plain words saying what
  changed, no `type(scope):` prefix, never a Claude/AI co-author or "generated with" line.
  **[gate]** commit hook → `gsdf commit-check`.
- **When gsdf misbehaves:** `gsdf bug "<command, what you expected, what happened>" --class <…>`
  and carry on. Never rename, symlink or hand-edit `.planning/` structure to get around it.

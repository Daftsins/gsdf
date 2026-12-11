# Review rules — root causes, not patches

Used by `/code-review` at `/gsdf:approve` on the phase's uncommitted diff. Report only what the
diff introduces or makes worse. For each finding: the file and line, which rule, why it hides a
cause rather than fixing one, and the fix that removes the cause. No style comments.

## Flag

1. **Special cases for one scenario.** A branch, flag or early return keyed on one host, DAW,
   browser, device, OS, sample rate, block size, file name, count or ID that makes a symptom
   go away. If general code can't handle the case, the general code is wrong.
2. **Unexplained constants.** A new or changed tuning number, timeout, offset, gain, threshold
   or retry count with no source (spec, measurement or derivation) in a comment beside it.
   Words like "tuned", "empirical", "fudge", "magic", "provisional", "seems to work" are flags.
   The comment `set by ear, <date>, tuning session N` (written by `gsdf tune bake`) is a source.
3. **Moved gates.** A threshold or tolerance loosened; a test skipped, disabled, deleted,
   marked expected-fail or made to catch and ignore; an assertion weakened; an expected value
   rewritten or a golden/reference file regenerated in the same change as the code it judges;
   a protected file changed. Any of these needs the user's explicit OK.
4. **Copy-paste that belongs in a shared core.** The same fix or logic added in two or more
   places, or a quirk worked around in one product that every product shares. It belongs in
   the shared code, once.
5. **Fixes without a failing check.** Behaviour changed to fix a bug with no test or check that
   would have failed before the change and passes after it. A new check that can't fail (it
   asserts nothing, runs nothing, or passes on the old code) counts too.
6. **Hedged causes.** A comment, summary or log line that explains a fix with "seems", "may",
   "probably", "not confirmed", "for some reason", or a fix applied with no cause stated at
   all. A cause names the mechanism.
7. **Errors swallowed to pass.** A catch, default or fallback that turns a failure into a
   silent wrong value (NaN to 0, missing to empty, error to success) without the cause found.

## Don't flag

Formatting, naming taste, or anything the diff doesn't touch. When unsure whether a number has
a source, ask for it rather than reporting it as a bug.

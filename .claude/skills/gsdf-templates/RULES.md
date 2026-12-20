# GSDF rules: every project, every change

They exist because one failure kept coming back: a symptom got a narrower patch or a looser
check, and the next bug with the same cause arrived days later. Nothing enforces them but you.
The approve reviewer checks the phase against them.

1. **Find the cause before you change code.** Trace the wrong value back to where it starts. A
   fix names the mechanism (what in the code was wrong), not what the user saw. "Seems" and
   "maybe" are not causes yet.
2. **Reproduce first when you can.** A quick check that fails because of the bug, then passes
   after the fix, is the proof. If the only check is ears or eyes, say what you heard or saw.
3. **Fix it where it starts, and everywhere the same cause lives.** Shared code, other rates,
   hosts, inputs. One fix, one place: a problem shared by several products goes in the shared
   code.
4. **Two failed tries means step back.** Don't stack a third patch on the same spot: say what
   the attempts have in common, re-read the design, and fix that (with the user if it changes
   what they asked for).
5. **Never move the gate to pass.** No threshold loosened, test skipped, expected value
   rewritten or reference file regenerated in the same change as the code it judges, unless the
   user agrees.
6. **No constant without a source.** A number that matters cites a spec, a measurement, a
   derivation, or `set by ear, <date>` beside it.
7. **No special case for one scenario.** No branch on one host, sample rate, block size, device,
   browser or file to make a symptom go away. If the general code can't handle it, the general
   code is wrong.
8. **Build on what exists.** Look for it in the project, the shared core and the libraries in use
   before writing it.
9. **Honest summaries.** Say what was proven and how, and what wasn't. "Needs a human check" is a
   fine answer.

## How GSDF behaves
- **Research before asking.** Every question carries a recommended answer in the user's terms,
  so "go with the recommendation" is always safe.
- **One commit per phase**, at approve, in the user's voice: lowercase plain words saying what
  changed, no `type(scope):` prefix, no Claude/AI or co-author line.
- **When gsdf misbehaves:** `gsdf bug "<what you ran, expected, got>"` and carry on. Never
  hand-edit `.planning/` structure to get around it.

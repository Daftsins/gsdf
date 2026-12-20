# Plugin rules (on top of the universal ones)

The user is an audio engineer: talk in sound, signal flow and feel. Technical choices come with a
recommended answer explained in those terms.

P1. **Match a reference by measuring how it works, not by fitting until it nulls.** Identify the
    structure from measurements (transfer function, level sweep, swept sine, step response),
    model the mechanism, compute constants from the measurement. The null is the final check,
    not the loop. Tuning a designed sound by ear is fine: the value is cited `set by ear, <date>`.
P2. **Prove it where it ships:** 44.1/48/96 kHz, block sizes including 1 and odd sizes, several
    input levels, a parameter sweep.
P3. **Real-time safety:** no allocation, lock, file or network I/O on the audio thread; denormals
    flushed; NaN never reaches the output.
P4. **A shared module's sound changes only on purpose.** A change in shared code reaches every
    plugin; its reference render must pass, or be re-recorded with the owner's OK.
P5. **Host quirks live in the shared code**, never in one plugin.
P6. **Numbers worth tuning by ear go in the `kTuning` table**, not loose in the code: each row is a
    `tune · <name>` control in the tuning build, so the owner can move it while playing. A new plugin
    (`gsdf kit new`) starts with the table; a plan that adds a by-ear number adds a row.
P7. **SDK first.** Before building anything, follow the `gsdf-sdk` skill's "Use what the SDK
    already does": search the SDK, build only what it lacks; a general missing piece goes into the
    SDK, not the plugin.

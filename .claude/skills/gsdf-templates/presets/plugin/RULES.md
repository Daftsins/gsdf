# Plugin rules (in addition to the universal ones)

The user is an audio engineer: talk in sound, signal flow and feel. Technical choices come with
a recommended answer explained in those terms.

P1. **Match a reference by measuring how it works, not by tuning until it nulls.**
    1. Decide per block, before measuring: *bit-match* (replicate its arithmetic) or *perceptual
       match* (behaviour within stated tolerances). Don't switch mid-phase.
    2. Identify the structure from measurements: transfer function as a ratio of two renders
       (magnitude + phase) for linear stages; level sweep, exponential swept sine (harmonic
       orders) and step/burst responses for nonlinear ones.
    3. Model the mechanism, then compute constants from the measurement (−3 dB point, slope,
       time constant) — never from minimising the null.
    4. The null is the final check, not the loop.
    5. Stop fitting when optima disagree across rates/levels or a fit lands on its search edge:
       the structure is wrong. Write it down as a finding, don't loosen the threshold.
    6. Fitting is allowed only for an identified mechanism, with a held-out fixture (another
       rate, level or material) that must also pass; the fixtures are recorded beside the constant.
    Tuning a *designed* sound by ear is not the fitting P1 forbids: the owner listens in a tuning
    session and picks a value, and it is cited `set by ear, <date>, tuning session N`. Fitting numbers
    until a reference nulls is still not allowed; P1 governs matching a reference. A set-by-ear value
    never changes a reference recording without the owner's OK (P5).
P2. **Prove it at every point it ships at**: 44.1/48/96 kHz, block sizes including 1 and odd
    sizes, at least three input levels, and a parameter sweep. One rate, one level or an
    impulse-only null proves nothing about the others.
P3. **No free normalisation in a comparator.** Gain and delay come from the reference's spec or
    latency report and stay fixed; never re-fitted per run to shrink the residual.
P4. **Real-time safety is not negotiable**: no allocation, lock, file or network I/O on the
    audio thread (`ctest` includes the allocation test). Denormals flushed; NaN never reaches
    the output.
P5. **A module's sound changes only on purpose.** A fix or change in a shared module reaches every
    plugin, and an update may change a plugin's sound; its reference recording fails until it is
    re-recorded with the maker's OK, so no sound changes by accident. No module versions.
    Every plugin's render-compare must pass before it ships with a new kit.
P6. **Host quirks live in the shared core**, never in one plugin.
P7. **Thresholds are measured, rounded outward, tightened when the code improves, never
    loosened** — and the file is listed under `protected` in config.json.
P8. **SDK first: use as much of the SDK as we can, that's why we have it.** Before building
    anything, follow "Use what the SDK already does" in the kit's `gsdf-sdk` skill: search the
    SDK for it, build only what it lacks, and a general missing piece goes into the SDK, not
    this project. Requirements and plans say what they took from the SDK.

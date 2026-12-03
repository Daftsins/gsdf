# plugin preset (audio effects and instruments)
The user is an audio engineer: talk in sound and signal flow; every technical question comes with a
researched recommendation explained in those terms. Rules: presets/plugin/RULES.md (on top of RULES.md).

Status: the plugin kit — GSDF's own pinned copy of the Sonore SDK (Apache-2.0), a shared module
library every plugin builds from, and Dev Bench for tuning by ear — is being built. Until it ships, new-project sets up the plugin's
own build and writes its checks into `verify` in this order:
  build → ctest (offline render: no NaN/silence; audio-thread allocation test) →
  clap-validator → pluginval --strictness-level 10 (VST3) → auval (macOS AU)
and lists reference-match measurements (transfer function, harmonic sweep, step response) as
verify steps whenever the plugin models or matches another device.

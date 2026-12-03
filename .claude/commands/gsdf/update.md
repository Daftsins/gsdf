---
description: Update GSDF to the newest release
effort: low
allowed-tools: [Bash]
---

Arguments: `$ARGUMENTS`

Run `gsdf update` (add `--main` or `--force` only if the user typed them). Typing the command is
the go-ahead; ask nothing. Report in at most two lines:
- **Updated:** "GSDF <old> → <new>. Restart Claude Code to load the new commands." Plus anything
  new it printed.
- **Already current:** "GSDF <version> is the newest release."
- **Refused or failed:** why, in plain words, and what would fix it. Never add `--force` yourself.

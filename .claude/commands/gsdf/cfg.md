---
description: See or change how GSDF behaves in this project
argument-hint: "[<setting> <value>]"
effort: low
allowed-tools: [Bash, AskUserQuestion]
---

Arguments: `$ARGUMENTS`

The CLI owns the settings and validates every value; never edit `config.json` by hand.

**With a setting and a value:** `gsdf cfg <setting> <value>`, print its line, done.

**With nothing:** show `gsdf cfg`'s table. Then one multi-select question, "Which do you want to
change?", offering the ones that matter most, each explained in plain words:

| setting | what it means |
|---|---|
| `auto` | **On:** after the questions and the mockups, I build the rest and hand you one finished thing. **Off:** I stop after every phase. |
| `plain_language` | **On:** everyday words; I decide the technical things. |
| `executor_model` | Which model writes the code. `sonnet` (recommended) is cheaper; a plan it can't finish is retried on `opus`. |
| `review` | **On (recommended):** approve checks the phase's changes for patches that hide a cause before committing. |
| `rebuild` | The command that builds **and installs**; for a plugin it ends with the plugin where the DAW finds it. |

The rest (`phases_per_milestone`, `ui_first`, `ui_style`, `research`, `verify_timeout`) get one
line; change them only if asked. For each pick, ask its value (current one marked, a
recommendation first), run `gsdf cfg <setting> <value>`, and say when it takes effect.
